# Tasks: Order Checkout

**Input**: Design documents from `/specs/001-order-checkout/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

## Phase 1: Setup (Shared Infrastructure)

- [X] T001 Create Python package directories `src/api/`, `src/application/`, `src/domain/`,
  `src/infrastructure/db/`, and `src/infrastructure/payments/` per `plan.md`
- [X] T002 Create pytest directories `tests/unit/`, `tests/integration/`, and
  `tests/contract/` per `plan.md`
- [X] T003 Add Python 3.11+ project dependencies for Flask, pytest, HTTP calls, and SQLite/PostgreSQL
  access in the project dependency manifest
- [X] T004 Add isolated SQLite test configuration and PostgreSQL environment configuration
  in `src/infrastructure/db/connection.py`

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before any user story implementation.

- [X] T005 Create Flask application factory and JSON response setup in `src/api/app.py`
- [X] T006 Implement RFC 7807 Problem Details response helpers for `type`, `title`, `status`,
  `detail`, and `traceId` in `src/api/problem_details.py`
- [X] T007 [P] Define shared domain models in `src/domain/models.py`, including the
  canonical constraints for `Order.order_id`, `Order.buyer_id`, `Order.status`,
  `Order.total_amount`, `Order.currency`, `Order.payment_id`, `Order.trace_id`,
  `Order.created_at`, `Order.updated_at`, `Order Item.item_id`,
  `Order Item.quantity`, `Order Item.unit_price`, `Order Item.line_total`,
  `Payment Attempt.order_id`, `Payment Attempt.attempt`, `Payment Attempt.amount`,
  `Payment Attempt.currency`, `Payment Attempt.outcome`, and
  `Payment Attempt.idempotency_key` from `data-model.md`
- [X] T008 [P] Define the payment domain port and domain outcome types in
  `src/domain/payment_port.py`
- [X] T009 Create the repository interface and shared SQLite transaction helpers in
  `src/infrastructure/db/order_repository.py`
- [X] T010 [P] Add test fixtures for Flask, SQLite, trace identifiers, and mock payment
  dependencies in `tests/conftest.py`

**Checkpoint**: Foundation is ready; user story test phases may begin.

## Phase 3: Payment Boundary Failure Tests (409 and 502) (Priority: P3)

**Goal**: Specify and prove HTTP 409, HTTP 502, and timeout compensation behavior before
implementation code.

**Independent Test**: Configure deterministic payment outcomes for 409, 502, and timeout,
submit valid checkout requests, and verify cancelled persisted orders plus RFC 7807 responses.

### Tests for Payment Failure Compensation — Write Before Implementation

- [X] T011 [P] [US3] Create mock payment 409 contract test for
  `POST /v1/payments` with `Idempotency-Key` and conflict payload in
  `tests/contract/test_payment_contract.py`
- [X] T012 [P] [US3] Create mock payment 502 contract test for
  `POST /v1/payments` with gateway failure payload in
  `tests/contract/test_payment_contract.py`
- [X] T013 [P] [US3] Create payment timeout contract test for the bounded payment port in
  `tests/contract/test_payment_contract.py`
- [X] T014 [P] [US3] Create integration test for HTTP 409 checkout in
  `tests/integration/test_order_checkout_failures.py`, asserting HTTP 409 and
  RFC 7807 `traceId`
- [X] T015 [P] [US3] Create integration test for HTTP 502 checkout in
  `tests/integration/test_order_checkout_failures.py`, asserting HTTP 502 and
  `CANCELLED` state
- [X] T016 [P] [US3] Create integration test for payment timeout in
  `tests/integration/test_order_checkout_failures.py`, asserting HTTP 502 and
  `CANCELLED` state
- [X] T017 [US3] Verify all payment-failure tests fail before implementing the ACL,
  orchestrator, repository transition, or controller

**Checkpoint**: 409/502/timeout tests are written and demonstrate the missing behavior.

## Phase 4: Implement Payment Failure Compensation (Priority: P3)

**Goal**: Implement the Anti-Corruption Layer and compensation flow needed to make the
payment-failure tests pass.

**Independent Test**: Rerun only `tests/contract/test_payment_contract.py` and
`tests/integration/test_order_checkout_failures.py`.

- [X] T018 [P] [US3] Implement HTTP 409, HTTP 502, and timeout mapping in
  `src/infrastructure/payments/payment_acl.py`
- [X] T019 [P] [US3] Implement bounded `POST /v1/payments` transport calls and
  `checkout-{orderId}-attempt-{attempt}` from `data-model.md` in
  `src/infrastructure/payments/payment_http_client.py`
- [X] T020 [US3] Implement `PENDING -> CANCELLED` persistence and terminal-state guards for
  `Order.status` in `src/infrastructure/db/order_repository.py`
- [X] T021 [US3] Implement payment conflict/gateway outcomes and compensation orchestration in
  `src/application/order_checkout_service.py`
- [X] T022 [US3] Implement 409 and 502 Problem Details responses for checkout in
  `src/api/orders_controller.py`
- [X] T023 [US3] Rerun payment-failure tests and correct implementation until T011-T016 pass

**Checkpoint**: Payment conflict and gateway failures are independently compensated and tested.

## Phase 5: Successful Checkout (Priority: P1) 🎯 MVP

**Goal**: Create and persist a paid order after successful payment.

**Independent Test**: Submit a valid checkout and verify HTTP 201, exact total, payment identifier,
and persisted `PAID` order.

### Tests for Successful Checkout — Write Before Implementation

- [X] T024 [P] [US1] Create contract test for successful payment request and HTTP 201 response
  in `tests/contract/test_payment_contract.py`
- [X] T025 [P] [US1] Create integration test for valid checkout in
  `tests/integration/test_order_checkout_success.py`
- [X] T026 [P] [US1] Create SQLite repository tests for `PAID` persistence and fixed total
  in `tests/unit/test_order_repository.py`
- [X] T027 [US1] Run new US1 tests and confirm they fail before success implementation

### Implementation for Successful Checkout

- [X] T028 [P] [US1] Define canonical field constraints for `Order.order_id`,
  `Order.buyer_id`, `Order.currency`, `OrderItem.item_id`, `OrderItem.quantity`,
  `OrderItem.unit_price`, and `PaymentAttempt.payment_id` from `data-model.md` in
  `src/domain/models.py`
- [X] T029 [P] [US1] Implement exact two-decimal total calculation and
  `OrderItem.line_total` validation in `src/application/order_checkout_service.py`
- [X] T030 [US1] Implement order creation and `PENDING -> PAID` repository methods,
  including `Order.total_amount`, `Order.payment_id`, and `PaymentAttempt.payment_id`,
  in `src/infrastructure/db/order_repository.py`
- [X] T031 [US1] Implement successful-payment mapping to domain success and
  `Idempotency-Key` creation in `src/infrastructure/payments/payment_acl.py`
- [X] T032 [US1] Implement Flask `POST /v1/orders` success response with `orderId`,
  `status`, `paymentId`, and `totalAmount` in `src/api/orders_controller.py`
- [X] T033 [US1] Run success tests and correct implementation until AC-1, AC-2, and AC-3 pass

**Checkpoint**: User Story 1 is independently functional and testable as the MVP.

## Phase 6: Invalid Checkout Validation (Priority: P2)

**Goal**: Reject empty item lists and non-positive quantities without payment or persistence.

**Independent Test**: Submit invalid requests and verify HTTP 400, RFC 7807 responses, no payment
call, and no order record.

### Tests for Invalid Checkout — Write Before Implementation

- [X] T034 [P] [US2] Create empty-items checkout test in
  `tests/integration/test_order_checkout_validation.py`
- [X] T035 [P] [US2] Create non-positive-quantity checkout test in
  `tests/integration/test_order_checkout_validation.py`
- [X] T036 [US2] Verify validation tests fail before implementing validation code

### Implementation for Invalid Checkout

- [X] T037 [P] [US2] Implement input validation for `OrderItem.quantity > 0` and
  `OrderItem.unit_price > 0` from `data-model.md` in
  `src/application/order_checkout_service.py`
- [X] T038 [P] [US2] Implement empty `items` validation in
  `src/api/orders_controller.py`
- [X] T039 [US2] Return HTTP 400 RFC 7807 responses without repository or payment calls in
  `src/api/orders_controller.py`
- [X] T040 [US2] Run validation tests and confirm AC-5 passes

**Checkpoint**: Invalid checkout requests have no external or database side effects.

## Phase 7: Polish and Cross-Cutting Concerns

- [X] T041 [P] Align implementation field names and OpenAPI responses with
  `specs/001-order-checkout/contracts/openapi.yaml`
- [X] T042 [P] Add unit tests for trace propagation and Problem Details response fields in
  `tests/unit/test_problem_details.py`
- [X] T043 [P] Add unit tests for terminal state guards and exact decimal totals in
  `tests/unit/test_order_repository.py`
- [X] T044 Add retry and idempotency edge-case coverage for
  `PaymentAttempt.idempotency_key` in `tests/integration/test_order_checkout_failures.py`
- [X] T045 Run the complete pytest suite and `quickstart.md` validation scenarios
- [X] T046 Review implementation against RFC 7807, ACL, SQLite, PostgreSQL, and pytest
  requirements in `.specify/memory/constitution.md`

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies and can start immediately.
- **Foundational (Phase 2)**: Depends on Setup; blocks all user story work.
- **Payment Failure (Phases 3-4)**: Starts after Foundation. Tests precede payment implementation.
- **Successful Checkout (Phase 5)**: Starts after Foundation and can follow the failure phase.
- **Invalid Checkout (Phase 6)**: Starts after Foundation and can proceed independently after
  shared domain validation types exist.
- **Polish (Phase 7)**: Depends on all desired user stories.

### User Story Dependencies

- **US3 (P3)**: Independent and must receive test-first priority.
- **US1 (P1)**: Independent after Foundation; uses shared repository and payment port.
- **US2 (P2)**: Independent after Foundation; must not invoke payment or repository for invalid
  input.

### Within Each Story

- Write and run tests before implementation.
- Domain models and repository constraints precede orchestrator logic.
- Orchestrator precedes controller integration.
- Complete and validate one story before moving to the next priority.

## Parallel Execution Examples

### Payment Failure Priority

```text
T011, T012, T013, T014, T015, and T016 are independent file/test fixtures and may run together.
T018 and T019 may run together after tests fail.
T020, T021, and T022 depend on their corresponding boundary contracts but may be prepared in
parallel by separate developers.
```

### Successful Checkout

```text
T024, T025, T026, T028, and T029 can proceed independently once Foundation is complete.
T030, T031, and T032 integrate those components after their prerequisite ports exist.
```

### Invalid Checkout

```text
T034 and T035 can run in parallel.
T037 and T038 can run in parallel before T039/T040.
```

## Implementation Strategy

### MVP First

1. Complete Setup and Foundational phases.
2. Write and observe failure for US3 payment-failure tests.
3. Implement US3 compensation.
4. Write and implement US1 successful checkout.
5. Stop and validate the MVP before implementing US2.

### Incremental Delivery

1. Foundation ready.
2. Deliver payment-failure compensation.
3. Add successful checkout.
4. Add invalid-input validation.
5. Complete cross-cutting polish.

## Notes

- All tasks use the required checkbox, sequential ID, optional `[P]`, and story `[USn]` format.
- User-story phases contain exact file paths for executable work.
- Test tasks explicitly precede implementation within US3, US1, and US2.
- `data-model.md` constrained fields are cited directly in implementing tasks.
