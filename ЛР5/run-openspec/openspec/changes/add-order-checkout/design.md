# Design

## Context

The change directory contains no service implementation, database schema, or test suite. The lab README identifies the target as a Python/Flask service backed by PostgreSQL; see `proposal.md` for motivation and `specs/orders/spec.md` for the observable contract. The payment mock accepts `POST /v1/payments`, requires `Idempotency-Key: checkout-{orderId}-attempt-1`, and uses RUB amounts.

## Goals / Non-Goals

**Goals:**
- Keep validation and amount calculation ahead of database and payment side effects.
- Persist a recoverable order state before the remote payment call, then persist its terminal outcome.
- Make the payment request repeat-safe for a given order and map payment outcomes to the specified client contract.

**Non-Goals:**
- Add a payment-refund endpoint or change the mock payment service.
- Add inbound request deduplication for `POST /v1/orders`; the specified idempotency key protects the payment attempt for a given order.
- Choose a framework, database driver, or migration tool not evidenced in the project.

## Decisions

1. **Validate and calculate before side effects.** Validate the required fields, non-empty items, positive quantities, positive prices, and the agreed maximum of two fractional digits for each price. Treat money as exact decimal/minor-unit values rather than binary floating point; calculate the total from unit price times quantity and ensure it fits `NUMERIC(12,2)`. Reject invalid or unrepresentable totals with HTTP 400 Problem Details before inserting an order or calling payments. Assume line-item quantities are whole units unless the eventual API model establishes otherwise.
   - *Alternative considered:* round prices or totals to two digits. Rejected because it can change the amount charged; the agreed behavior is to reject prices with excess precision.

2. **Persist before calling the payment service, without holding a DB transaction over the network.** Insert the order with its calculated total and a non-terminal payment-pending status, commit, then invoke the payment service. Use the existing equivalent status if one exists; otherwise introduce `PENDING`. On HTTP 201 with `SUCCEEDED`, update `payment_id` and status to `PAID` atomically. On HTTP 409, HTTP 502, or timeout, update status to `CANCELLED` before returning the corresponding error. Keep database transactions scoped to each local write.
   - *Alternative considered:* hold one database transaction open throughout the HTTP request. Rejected because remote latency would keep locks and connections occupied and the database cannot atomically commit the external payment.

3. **Use the contract's stable payment key and payload.** Send the generated `orderId`, exact total as `amount.value`, `currency: "RUB"`, and `Idempotency-Key: checkout-{orderId}-attempt-1`. Any retry for the same order must reuse this key rather than create another payment attempt key.
   - *Alternative considered:* generate a random key per HTTP retry. Rejected because it would defeat payment deduplication.

4. **Translate errors at the order API boundary.** For payment HTTP 409, return 409; for HTTP 502 or connection timeout, return 502. Return Problem Details fields `type`, `title`, `status`, and `detail`, preserving an upstream `traceId` when available. If a timeout has no upstream response, use the order request's trace identifier. Use the service's standard RFC 7807 response for validation errors and ensure those responses are emitted before any side effects.
   - *Alternative considered:* return a generic 500 for all payment failures. Rejected because it hides the specified conflict/gateway distinction from clients.

5. **Use an additive PostgreSQL SQL migration and psycopg repository.** Store the order and its items in PostgreSQL, with `total_amount NUMERIC(12,2)`, `payment_id`, and constrained lifecycle states. Keep the migration idempotent and preserve existing data if later applied to a populated database.
   - *Alternative considered:* assume a specific ORM or create a standalone schema mechanism. Rejected because no implementation or migration tooling is present in the inspected project.

## Risks / Trade-offs

- [A payment may succeed remotely while the response times out, leaving the order marked `CANCELLED`] → Reuse the same idempotency key for any retry and preserve trace information; the mock contract provides no refund or reconciliation operation, so automatic recovery is outside this change.
- [The process may stop after inserting a pending order or after payment succeeds but before local state is updated] → Keep payment calls idempotent and make the local outcome update transactional; durable reconciliation is a follow-up if the service requires recovery from process crashes.
- [Concurrent checkout requests can create separate orders because the contract has no inbound idempotency key] → Do not claim request-level deduplication; retain the payment key's uniqueness per order.
- [Database precision or overflow may differ across drivers] → Validate representable amounts before persistence and verify the actual database column is `NUMERIC(12,2)`.

## Migration Plan

1. Add or adapt the order schema through the project's existing migration mechanism, preserving existing records.
2. Deploy the order endpoint and payment integration after the schema is available.
3. Roll back by disabling/removing the endpoint first; revert the additive schema migration only if no order data depends on it. Do not remove persisted order data as part of routine rollback.

