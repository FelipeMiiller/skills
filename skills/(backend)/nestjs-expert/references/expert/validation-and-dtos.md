> **Rule override (see `SKILL.md` rule 3):** Zod (`nestjs-zod` — global `ZodValidationPipe` + `createZodDto()` / `@Z()`) is the default validation layer in controllers. See `references/pragmas/zod-only-validation.md`. All `class-validator` / `class-transformer` / `ValidationPipe` snippets below are **legacy only** for existing codebases; keep the DTO separation principles, translate the validation to Zod.

# Validation & DTOs

DTOs define the contract at the edge. Validation runs before business logic.
Transformation maps transport shapes to domain shapes.

---

## 1. DTOs Separate Request, Response, and Internal Models

**Impact:** HIGH
**Tags:** dtos, separation, contracts

Never reuse the database entity as the request DTO or response DTO. Different shapes,
different validation rules, different evolution paths.

**Incorrect:**
```typescript
// user.entity.ts AND request dto — same shape
export class CreateUserDto {
  @IsEmail() email: string;
  @IsString() password: string;
  id?: string; // leaked from entity
  createdAt?: Date; // server-only field exposed to client
}
```

**Correct:**
```typescript
// request
export class CreateUserRequestDto {
  @IsEmail() email: string;
  @IsString() @Length(8, 100) password: string;
}

// response
export class UserResponseDto {
  id!: string;
  email!: string;
  createdAt!: string;

  static from(user: User): UserResponseDto { /* map */ }
}

// internal entity (orm-specific)
@Entity() export class UserEntity { /* ... */ }
```

**Why:** Reusing entities across the wire couples API evolution to DB evolution and
exposes internal fields (passwords, internal flags).

---

## 2. Enable `ValidationPipe` Globally

**Impact:** CRITICAL
**Tags:** validation, global-pipe

Register `ValidationPipe` once with `APP_PIPE`. Never `@UsePipes(ValidationPipe)` on
every controller.

**Incorrect:**
```typescript
@Controller('users')
@UsePipes(new ValidationPipe({ whitelist: true })) // ❌ repetitive
export class UsersController {}
```

**Correct:**
```typescript
@Module({
  providers: [
    { provide: APP_PIPE, useFactory: () => new ValidationPipe({
      whitelist: true,
      forbidNonWhitelisted: true,
      transform: true,
      transformOptions: { enableImplicitConversion: false },
      exceptionFactory: (errors) => new ValidationException(errors),
    }) },
  ],
})
export class AppModule {}
```

**Why:** `whitelist + forbidNonWhitelisted` blocks mass-assignment. `transform` enables
type coercion (e.g., `@Param('id') id: number`). Central registration prevents gaps.

---

## 3. Use `@IsXxx` for Required, `@IsOptional` for Optional

**Impact:** HIGH
**Tags:** validation, optional-fields

`@IsOptional()` only short-circuits if the value is `null` or `undefined`. Don't
rely on TypeScript's `?` to skip validation — it doesn't.

**Incorrect:**
```typescript
export class UpdateUserDto {
  @IsEmail() email?: string; // ❌ empty string '' fails; null/undefined pass through
}
```

**Correct:**
```typescript
export class UpdateUserDto {
  @IsOptional() @IsEmail() email?: string;
  @IsOptional() @IsString() @Length(2, 50) name?: string;
}
```

**Why:** Without `@IsOptional`, an empty string or omitted body field triggers
validation failure.

---

## 4. Custom Validators Live in `src/common/validators/`

**Impact:** MEDIUM
**Tags:** validation, custom-validators, reusability

For domain rules not covered by class-validator decorators, write a custom
`ValidatorConstraint` and apply via `@ValidatorConstraint` + `@Validate(...)`.

**Incorrect:**
```typescript
export class CreateOrderDto {
  @IsString() sku: string;
  // duplicate the SKU validation in service, controller, and another service
}
```

**Correct:**
```typescript
@ValidatorConstraint({ async: true })
export class IsUniqueSkuConstraint implements ValidatorConstraintInterface {
  constructor(private products: ProductsService) {}
  async validate(sku: string) { return !(await this.products.existsBySku(sku)); }
  defaultMessage() { return 'sku $value already exists'; }
}

export function IsUniqueSku(validationOptions?: ValidationOptions) {
  return (object: object, propertyName: string) =>
    registerDecorator({ target: object, propertyName, options: validationOptions,
      constraints: [], validator: IsUniqueSkuConstraint });
}

export class CreateOrderDto {
  @IsString() @IsUniqueSku() sku: string;
}
```

**Why:** Custom validators keep DTOs declarative and reuse domain logic.

---

## 5. `class-transformer` for `@Type` and `@Transform`

**Impact:** HIGH
**Tags:** transformation, nested-dtos

Nested objects and arrays need `@Type(() => NestedDto)` so `ValidationPipe` knows
how to validate them.

**Incorrect:**
```typescript
export class CreateOrderDto {
  @IsArray() @ValidateNested({ each: true }) items: OrderItemDto[];
  // ❌ without @Type, items remain plain objects
}
```

**Correct:**
```typescript
export class CreateOrderDto {
  @IsArray()
  @ValidateNested({ each: true })
  @Type(() => OrderItemDto)
  items!: OrderItemDto[];
}

export class OrderItemDto {
  @IsString() sku!: string;
  @IsInt() @Min(1) quantity!: number;
}
```

**Why:** Without `@Type`, `class-transformer` skips nested DTOs and validation
silently fails.

---

## 6. Sanitize String Inputs

**Impact:** HIGH
**Tags:** security, xss, sanitization

Strip control characters, normalize whitespace, and reject overly long strings to
prevent injection.

**Incorrect:**
```typescript
export class CreatePostDto {
  @IsString() title: string; // accepts '\n\n\n<script>...'
}
```

**Correct:**
```typescript
@Transform(({ value }) => typeof value === 'string' ? value.trim().replace(/\s+/g, ' ') : value)
@IsString() @MaxLength(200)
title!: string;
```

**Why:** Trusting raw input is the root cause of XSS, log injection, and oversized
payload bugs.

---

## 7. DTOs Documented with Swagger Decorators

**Impact:** MEDIUM
**Tags:** swagger, api-documentation, dx

Pair every DTO with `@ApiProperty` so Swagger is accurate.

**Incorrect:**
```typescript
export class CreateUserDto {
  email: string;
  password: string;
}
```

**Correct:**
```typescript
export class CreateUserDto {
  @ApiProperty({ example: 'user@example.com', description: 'Unique email' })
  @IsEmail() email!: string;

  @ApiProperty({ minLength: 8, description: 'User password (min 8 chars)' })
  @IsString() @Length(8, 100) password!: string;
}
```

**Why:** Swagger becomes the contract. Clients integrate against typed examples.

---

## 8. Use Zod When Type Inference Matters

**Impact:** MEDIUM
**Tags:** zod, typescript, type-inference

When DTOs double as TS types (especially for clients in tRPC or for validation that
shares types between frontend and backend), use `nestjs-zod` or pure Zod.

**Incorrect:**
```typescript
// Two sources of truth: class-validator decorators + TS types must be kept in sync
export class CreateUserDto {
  @IsEmail() email!: string;
}
type CreateUserInput = { email: string };
```

**Correct:**
```typescript
import { createZodDto } from 'nestjs-zod';
import { z } from 'zod';

const CreateUserSchema = z.object({
  email: z.string().email(),
  password: z.string().min(8).max(100),
});
export class CreateUserDto extends createZodDto(CreateUserSchema) {}
export type CreateUserInput = z.infer<typeof CreateUserSchema>;
```

**Why:** One schema, one type, no drift between validation and TS types.

---

## 9. Avoid Validating Optional Nested Objects Without `@ValidateNested`

**Impact:** MEDIUM
**Tags:** validation, nested

Optional nested objects still need `@ValidateNested` and `@Type` — `@IsOptional()`
doesn't apply to the children.

**Incorrect:**
```typescript
export class UpdateProfileDto {
  @IsOptional() @ValidateNested() address?: AddressDto;
  // ❌ without @Type, address fields aren't validated
}
```

**Correct:**
```typescript
export class UpdateProfileDto {
  @IsOptional() @ValidateNested() @Type(() => AddressDto)
  address?: AddressDto;
}
```

**Why:** Validation depth requires explicit opt-in per level.

---

## 10. Reject Undefined Body

**Impact:** MEDIUM
**Tags:** validation, http

For POST/PUT with a body, configure `ValidationPipe` to reject undefined bodies.

**Incorrect:**
```typescript
@Post() async create(@Body() dto: CreateUserDto) { /* dto = {} passes silently */ }
```

**Correct:**
```typescript
new ValidationPipe({
  whitelist: true,
  forbidNonWhitelisted: true,
  transform: true,
  stopAtFirstError: false,
})
// + custom guard or DTO with @IsNotEmptyObject() if needed
```

**Why:** Empty bodies slip through `@Body()` without strict validation.

---

## Reference

- https://docs.nestjs.com/techniques/validation
- https://github.com/typestack/class-validator
- https://github.com/typestack/class-transformer
- https://github.com/BenLorantfy/nestjs-zod
