# Tasks

## 1. Order persistence

- [x] 1.1 Add or update the order schema and migration for `total_amount NUMERIC(12,2)`, `payment_id`, and payment lifecycle status; verify the migration applies and the resulting column precision and scale are correct.
- [x] 1.2 Implement order persistence for the pending-to-`PAID` and pending-to-`CANCELLED` transitions; verify repository/database tests preserve the exact total and expected payment fields for each outcome.

## 2. Checkout endpoint and payment orchestration

- [x] 2.1 Implement request validation and exact total calculation before side effects; verify focused tests reject empty items, non-positive quantities, prices with more than two fractional digits, and unrepresentable totals without inserting an order or calling payments.
- [x] 2.2 Implement `POST /v1/orders` and the payment client using `POST /v1/payments`, RUB, and `Idempotency-Key: checkout-{orderId}-attempt-1`; verify a successful mock response returns HTTP 201 with the correct order fields and persists status `PAID`, `payment_id`, and `total_amount`.
- [x] 2.3 Map payment 409, 502, and timeout outcomes to the specified client status and RFC 7807 body, persisting `CANCELLED`; verify tests cover `type`, `title`, `status`, `detail`, `traceId`, and the timeout trace-id fallback.
- [x] 2.4 Document the checkout request/response, validation rules, payment behavior, and error responses in the project's API documentation; verify examples match the implemented contract and the mock payment payload.

## 3. Checkout integration verification

- [x] 3.1 Run the project's relevant integration test suite against the payment mock and database; verify AC-1 through AC-5, including that invalid input causes neither a database write nor a payment call.
- [x] 3.2 Run the project's configured lint, type-check, and build commands for the changed code; verify they complete without errors.
