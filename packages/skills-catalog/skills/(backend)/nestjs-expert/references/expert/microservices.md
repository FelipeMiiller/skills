# Microservices — Hybrid App, Transports, Queues

NestJS microservices use the same providers/controllers, but communicate via
transports (TCP, Redis, NATS, Kafka, RabbitMQ, gRPC) instead of HTTP.

---

## 1. Hybrid App: HTTP + Microservice Listeners

**Impact:** HIGH
**Tags:** hybrid-app, microservices, transports

A common pattern: same NestJS app exposes HTTP (for external clients) and microservice
listeners (for internal service-to-service). Use `app.connectMicroservice()`.

**Incorrect:**
```typescript
// Two separate apps — duplicated DI, configs, lifecycle
```

**Correct:**
```typescript
const app = await NestFactory.create(AppModule);
app.connectMicroservice<MicroserviceOptions>({ transport: Transport.TCP, options: { host: '0.0.0.0', port: 4001 } });
await app.startAllMicroservices();
await app.listen(3000); // HTTP on 3000, microservice on 4001
```

**Why:** Hybrid apps share providers, config, and lifecycle. Code paths diverge only
at the transport edge.

---

## 2. Message Patterns: `Event` vs `Message`

**Impact:** HIGH
**Tags:** message-patterns, event-driven, rpc

NestJS distinguishes:
- `@MessagePattern('cmd')` — request/response; client waits for reply.
- `@EventPattern('event')` — fire-and-forget; no reply expected.

**Incorrect:**
```typescript
// Using event pattern when caller needs the result
@EventPattern('user.create')
async create(@Payload() dto: CreateUserDto) { return this.users.create(dto); }
```

**Correct:**
```typescript
// caller needs the created user
@MessagePattern({ cmd: 'user.create' })
async create(@Payload() dto: CreateUserDto): Promise<UserResponseDto> {
  return this.users.create(dto);
}

// fire-and-forget (cache invalidation, audit)
@EventPattern('user.created')
async onUserCreated(@Payload() event: UserCreatedEvent) {
  await this.cache.invalidate(`user:${event.id}`);
}
```

**Why:** Mixing the two confuses timeouts and reply handling.

---

## 3. Use a Client Proxy for Service-to-Service Calls

**Impact:** HIGH
**Tags:** client-proxy, microservices, di

For service-to-service, inject `@Inject('SERVICE_NAME')` client proxy and call
`.send()` / `.emit()`.

**Incorrect:**
```typescript
// Direct TCP socket from one Nest service to another
import * as net from 'net';
const client = net.createConnection({ host: 'users-svc', port: 4001 });
```

**Correct:**
```typescript
// app.module.ts (in the calling service)
ClientsModule.register([
  { name: 'USERS_SERVICE', transport: Transport.TCP, options: { host: 'users-svc', port: 4001 } },
])

// service
@Injectable()
export class OrdersService {
  constructor(@Inject('USERS_SERVICE') private usersClient: ClientProxy) {}

  async create(dto: CreateOrderDto) {
    const user = await firstValueFrom(this.usersClient.send({ cmd: 'user.findById' }, dto.userId));
    if (!user) throw new UserNotFoundError(dto.userId);
    // ...
  }
}
```

**Why:** Client proxies handle serialization, timeouts, retries, and connection
pools.

---

## 4. Idempotent Message Handlers

**Impact:** CRITICAL
**Tags:** idempotency, microservices, reliability

Microservice messages can be delivered more than once (broker retries, network
blips). Handlers must be idempotent — check before mutating.

**Incorrect:**
```typescript
@EventPattern('order.completed')
async onOrderCompleted(@Payload() event: OrderCompletedEvent) {
  await this.payouts.create({ orderId: event.orderId, amount: event.amount });
  // duplicate event → duplicate payout
}
```

**Correct:**
```typescript
@EventPattern('order.completed')
async onOrderCompleted(@Payload() event: OrderCompletedEvent) {
  const existing = await this.payouts.findByOrderId(event.orderId);
  if (existing) return; // already processed
  await this.payouts.create({ orderId: event.orderId, amount: event.amount });
}
```

**Why:** "At-least-once" delivery is the standard. Without idempotency, every retry
double-charges.

---

## 5. Use a Saga / Orchestrator for Multi-Service Transactions

**Impact:** HIGH
**Tags:** saga, distributed-transactions, orchestration

When a business operation spans services (order → payment → inventory), implement
the saga pattern. NestJS doesn't ship a saga engine — design it explicitly.

**Correct:**
```typescript
@Injectable()
export class CreateOrderSaga {
  private steps = [
    { name: 'reserve-inventory', compensate: 'release-inventory' },
    { name: 'charge-payment', compensate: 'refund-payment' },
    { name: 'create-shipment', compensate: 'cancel-shipment' },
  ];

  async run(order: Order) {
    const completed: string[] = [];
    try {
      for (const step of this.steps) {
        await this.broker.send({ cmd: step.name }, order);
        completed.push(step.name);
      }
    } catch (err) {
      // compensate in reverse
      for (const step of completed.reverse()) {
        await this.broker.send({ cmd: step.compensate }, order).catch(/* log */);
      }
      throw err;
    }
  }
}
```

**Why:** Distributed transactions are impossible without explicit compensation.

---

## 6. Choose Transport by Use Case

**Impact:** MEDIUM
**Tags:** transports, selection

| Transport | Use when |
| --- | --- |
| **TCP** | Low-latency internal, no cross-language clients |
| **Redis** | Pub/sub + simple request/reply, low ops overhead |
| **NATS** | Lightweight, cloud-native, request/reply + pub/sub |
| **Kafka** | High-throughput event streaming, durable log, replay |
| **RabbitMQ** | Reliable queue semantics, complex routing, DLQ |
| **gRPC** | Polyglot (Go, Rust, Java), strict schemas, streaming |

**Why:** No transport is "best." Pick by durability, throughput, and consumer
language.

---

## 7. Set Timeouts on Every `client.send()`

**Impact:** HIGH
**Tags:** timeouts, reliability, microservices

A `send()` without a timeout can hang forever. Use `firstValueFrom` with a timeout,
or a `TimeoutInterceptor`.

**Incorrect:**
```typescript
const user = await firstValueFrom(this.usersClient.send({ cmd: 'user.findById' }, id));
// upstream is down → request hangs
```

**Correct:**
```typescript
const user = await firstValueFrom(
  this.usersClient.send({ cmd: 'user.findById' }, id).pipe(timeout(3000))
).catch(err => {
  if (err instanceof TimeoutError) throw new ServiceUnavailableError('users-svc');
  throw err;
});
```

**Why:** One slow service can exhaust the entire request budget.

---

## 8. Health Checks for Microservices

**Impact:** MEDIUM
**Tags:** healthcheck, microservices, kubernetes

Use `@nestjs/terminus` to expose `/health` over HTTP. Include broker, DB, and
dependency checks.

**Correct:**
```typescript
@Controller('health')
export class HealthController {
  constructor(
    private health: HealthCheckService,
    private db: TypeOrmHealthIndicator,
    private microservice: MicroserviceHealthIndicator,
  ) {}

  @Get()
  check() {
    return this.health.check([
      () => this.db.pingCheck('database'),
      () => this.microservice.pingCheck('redis', { transport: Transport.REDIS, options: {...} }),
    ]);
  }
}
```

**Why:** Kubernetes/load balancers need `/health` to route traffic and detect
failures.

---

## 9. Backpressure: Don't Queue Indefinitely

**Impact:** MEDIUM
**Tags:** backpressure, queues, rate-limiting

For Kafka/RabbitMQ consumers, set `prefetch` (RabbitMQ) or `maxBytes` (Kafka) to
apply backpressure. Unbounded queues cause memory blowup under load.

**Correct:**
```typescript
// Kafka
{ transport: Transport.KAFKA, options: { consumer: { groupId: 'orders', readUncommitted: false }, client: { ... } } }
// + handler concurrency limit via `ConcurrentModule` or per-worker scaling
```

**Why:** Without backpressure, a slow consumer accumulates millions of messages in
memory.

---

## 10. Versioned Events with Schema Registry

**Impact:** MEDIUM
**Tags:** events, versioning, schema-registry

Events evolve. Use a schema registry (Confluent, Apicurio) for Kafka or schema
versioning convention (`UserCreatedEventV2`) for NATS/Redis.

**Correct:**
```typescript
export class UserCreatedEventV1 {
  static readonly type = 'user.created.v1';
  readonly id!: string;
  readonly email!: string;
}
export class UserCreatedEventV2 {
  static readonly type = 'user.created.v2';
  readonly id!: string;
  readonly email!: string;
  readonly createdAt!: string; // new field
}
```

**Why:** Consumers must be able to detect and parse old vs new events. Otherwise
deployments break each other.

---

## Reference

- https://docs.nestjs.com/microservices/basics
- https://docs.nestjs.com/microservices/redis
- https://docs.nestjs.com/microservices/kafka
- https://microservices.io/patterns/data/saga.html
