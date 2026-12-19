# Billing Specification

**Approved**: 2026-10-25 - user: "Aprovado, pode seguir."

## Problem Statement

A member whose card fails keeps full access until someone notices in the provider
dashboard. Support absorbs the refund argument and the member learns that paying
is optional.

## Goals

- [ ] A failed charge suspends access within one billing cycle
- [ ] The member sees why their access was suspended

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
| --- | --- |
| Automatic retry of the charge | The provider owns the retry schedule |
| Refund automation | Finance owns refunds |

---

## Assumptions & Open Questions

Every ambiguity is resolved or recorded here - nothing is left silently unclear.

| Assumption / decision | Chosen default | Rationale | Confirmed? |
| --- | --- | --- | --- |
| Suspension timing | Immediate on webhook receipt | The member's card already failed | y (default) |
| Notice text | Portuguese | The product is Portuguese | y (default) |

**Open questions:** none - all resolved or logged above (required before the spec is confirmed).

---

## Definitions

Shared constants named once and cited by the criteria that use them.

| Constant | Value | Meaning |
| --- | --- | --- |
| `SUSPENSION_WINDOW_SECONDS` | 3600 | How long a suspension lasts before the next retry |
| `NOTICE_MAX_CHARS` | 500 | Ceiling on the suspension notice the member reads |

---

## User Stories

### P1: A failed charge suspends access

**User Story**: As a member, I want my access suspended when my charge fails so
that the service is not used for free.

**Why P1**: The whole pain point is unfunded access.

**Acceptance Criteria**
1. WHEN a charge fails THEN the system SHALL suspend the subscription. <!-- event-driven -->
2. The system SHALL notify the member within `SUSPENSION_WINDOW_SECONDS` of the failure. <!-- ubiquitous -->
3. IF the notice exceeds `NOTICE_MAX_CHARS` THEN the system SHALL truncate it. <!-- unwanted-behavior -->

**Independent Test**: Post a failed-charge webhook and read the subscription.

---

## Edge Cases

- IF the webhook is replayed THEN the system SHALL suspend the subscription only once.

---

## Requirement Traceability

| Requirement ID | Story | Acceptance criteria | Status |
| --- | --- | --- | --- |
| BILL-01 | P1: A failed charge suspends access | 1 | Pending |
| BILL-02 | P1: A failed charge suspends access | 2, 3 | Pending |

---

## Success Criteria

- [ ] The failed-charge webhook suspends the subscription
