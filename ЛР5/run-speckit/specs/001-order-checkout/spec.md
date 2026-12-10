# Feature Specification: Order Checkout

**Feature Branch**: `001-order-checkout`

**Created**: 2026-12-10

**Status**: Draft

**Input**: User description: "Прочитай файл spec.md в корне текущей папки и оформи по нему полную спецификацию функции создания и оплаты заказа (Order Checkout), сохранив требование, граничный случай, контракт mock-сервиса POST /v1/payments с заголовком Idempotency-Key и все критерии приёмки AC-1..AC-5."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Complete Successful Checkout (Priority: P1)

A buyer submits a valid order containing at least one item and positive prices. The system
creates the order, calculates and fixes the final amount, initiates payment, and confirms the
order with a paid status and payment identifier.

**Why this priority**: Successful checkout is the primary buyer journey and the MVP for order
creation and payment.

**Independent Test**: Submit one valid order to `POST /v1/orders`, have the payment service
return success, and verify that the buyer receives a confirmed paid order and the order is
stored.

**Acceptance Scenarios**:

1. **Given** a buyer provides a non-empty item list with positive prices and quantities,
   **When** the buyer submits the checkout request,
   **Then** the system returns HTTP 201 with `orderId`, `status: "PAID"`, `paymentId`, and the
   correctly calculated `totalAmount`.
2. **Given** payment succeeds,
   **When** the order and payment result are recorded,
   **Then** the order remains in `PAID` status with its payment identifier and exact total.

---

### User Story 2 - Prevent Invalid Checkout (Priority: P2)

A buyer submits an empty item list or a non-positive quantity. The system rejects the checkout
before any order or external payment action occurs and explains the problem in a structured
response.

**Why this priority**: Early validation protects payment providers, avoids invalid orders, and
gives buyers clear feedback.

**Independent Test**: Submit invalid checkout requests and verify HTTP 400, a structured
Problem Details response, no payment call, and no order record.

**Acceptance Scenarios**:

1. **Given** the item list is empty,
   **When** the buyer submits the checkout request,
   **Then** the system returns HTTP 400 in the Problem Details format and does not create an
   order or call payment.
2. **Given** an item has quantity less than or equal to zero,
   **When** the buyer submits the checkout request,
   **Then** the system returns HTTP 400 in the Problem Details format and does not create an
   order or call payment.

---

### User Story 3 - Compensate Failed or Conflicting Payment (Priority: P3)

A buyer submits a valid checkout, but the payment service reports an existing/conflicting
payment or is unavailable. The system avoids duplicate payment, cancels the order, and returns
a traceable structured failure to the buyer.

**Why this priority**: Payment failures must leave the order in a consistent terminal state and
prevent accidental repeated charges.

**Independent Test**: Submit valid checkout requests while the payment mock returns HTTP 409,
HTTP 502, or a timeout, then verify cancellation and the corresponding structured client
response.

**Acceptance Scenarios**:

1. **Given** the payment service returns HTTP 409 Conflict,
   **When** checkout reaches the payment outcome,
   **Then** the order is recorded as `CANCELLED` and the buyer receives HTTP 409 with an
   RFC 7807 Problem Details body containing `traceId`.
2. **Given** the payment service returns HTTP 502 or times out,
   **When** checkout reaches the payment outcome,
   **Then** the order is recorded as `CANCELLED` and the buyer receives HTTP 502 with an
   RFC 7807 Problem Details body containing `traceId`.

---

### Edge Cases

- The payment service reports that the payment is already completed for the same order.
- The payment service is unavailable, returns HTTP 502, or does not respond before timeout.
- The item list contains no items.
- An item has quantity zero or a negative quantity.
- A price or quantity could cause an incorrect, unbounded, or fractional-money calculation.
- A retry may repeat a checkout attempt for the same order.
- The correlation identifier `traceId` must remain available across the internal and client
  responses.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST accept a checkout request containing a buyer identifier and a
  non-empty list of item entries.
- **FR-002**: The system MUST calculate the order's final amount from item prices and quantities
  and preserve monetary precision to at least two decimal places.
- **FR-003**: The system MUST create an order record before payment and transition it to `PAID`
  only after successful payment confirmation.
- **FR-004**: The system MUST return HTTP 201 with `orderId`, `status: "PAID"`, `paymentId`, and
  `totalAmount` when payment succeeds.
- **FR-005**: The system MUST reject an empty item list with HTTP 400 and a Problem Details
  response.
- **FR-006**: The system MUST reject quantities less than or equal to zero with HTTP 400 and a
  Problem Details response.
- **FR-007**: The system MUST NOT call the payment service or persist an order for invalid
  checkout input.
- **FR-008**: The system MUST send payment requests to `POST /v1/payments`.
- **FR-009**: The system MUST send an HTTP header named `Idempotency-Key` with every payment
  request.
- **FR-010**: The `Idempotency-Key` value MUST be non-empty and unambiguously associated with
  both the order identifier and checkout attempt.
- **FR-011**: The system MUST interpret a successful payment response with status `SUCCEEDED`
  and persist the returned `paymentId`.
- **FR-012**: The system MUST transition the order to `CANCELLED` when payment returns HTTP 409,
  HTTP 502, or times out.
- **FR-013**: The system MUST return HTTP 409 for an idempotency conflict and HTTP 502 for an
  unavailable or timed-out payment service.
- **FR-014**: The system MUST return all API errors in RFC 7807 Problem Details format with
  `type`, `title`, `status`, and `detail`, plus `traceId` for traceable requests.
- **FR-015**: The system MUST prevent duplicate payment processing for an already processed
  checkout attempt.
- **FR-016**: The payment request and response contract MUST remain compatible with the
  mock-service contract specified below.

### Payment Service Contract

The adjacent Payment Service is represented by a mock and exposes:

- **Endpoint**: `POST /v1/payments`
- **Required header**: `Idempotency-Key: checkout-{orderId}-attempt-1`
- **Request body**:

  ```json
  {
    "orderId": "ord-10452",
    "amount": {
      "value": 2490.00,
      "currency": "RUB"
    }
  }
  ```

- **Success response** — HTTP 201 Created:

  ```json
  {
    "paymentId": "pay-7781",
    "status": "SUCCEEDED"
  }
  ```

- **Conflict or gateway response** — HTTP 409 Conflict or HTTP 502 Bad Gateway:

  ```json
  {
    "type": "https://example.com",
    "title": "Payment Conflict",
    "status": 409,
    "detail": "Оплата для заказа ord-10452 уже успешно проведена.",
    "traceId": "req-998123-abc"
  }
  ```

### Acceptance Criteria

- **AC-1 — Successful creation and payment**: With a valid checkout containing a non-empty item
  list and positive prices, and with the payment mock returning HTTP 201 and status `SUCCEEDED`,
  the system returns HTTP 201 with `orderId`, `status: "PAID"`, `paymentId`, and the correct
  `totalAmount`.
- **AC-2 — State persisted**: After successful checkout, the order record exists with status
  `PAID`, a populated payment identifier, and a final total with precision to two decimal
  places.
- **AC-3 — Idempotency key**: Every call to `POST /v1/payments` includes a non-empty
  `Idempotency-Key` that is uniquely associated with the order identifier.
- **AC-4 — Payment conflict or unavailable service**: For HTTP 409, HTTP 502, or payment timeout,
  the order is changed to `CANCELLED` and the buyer receives HTTP 409 or HTTP 502 with an RFC
  7807 response containing `type`, `title`, `status`, `detail`, and `traceId`.
- **AC-5 — Input validation**: For an empty item list or quantity less than or equal to zero,
  the system returns HTTP 400 in RFC 7807 format, makes no payment call, and creates no order
  record.

### Key Entities *(include if feature involves data)*

- **Order**: Represents a buyer checkout, including order identifier, buyer identifier, item
  list, total amount, status, payment identifier, and trace identifier.
- **Order Item**: Represents a purchasable entry, including item identifier, quantity, and
  positive price.
- **Payment**: Represents a payment attempt, including payment identifier, order identifier,
  amount, currency, status, and idempotency key.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of valid checkouts return a confirmed paid result or one documented
  payment-failure outcome.
- **SC-002**: 100% of invalid empty-item and non-positive-quantity requests are rejected before
  any payment attempt or order persistence.
- **SC-003**: 100% of conflict, gateway-failure, and timeout outcomes leave the order in
  `CANCELLED` status and return the matching HTTP status.
- **SC-004**: 100% of API error responses follow the required Problem Details fields and preserve
  `traceId` for traceable requests.
- **SC-005**: 100% of successful payment responses leave an order with status `PAID`, a payment
  identifier, and a two-decimal total.
- **SC-006**: 95% of successful first-attempt checkouts complete without buyer-visible retry or
  correction.

## Assumptions

- The buyer identifier and item identifiers are supplied by the existing checkout client.
- The payment service is remote and is unavailable only in the tested conflict, gateway-failure,
  or timeout conditions.
- Currency defaults to RUB for this feature unless the checkout contract explicitly provides a
  supported currency.
- Positive prices and quantities are the minimum valid monetary and quantity constraints.
- A timeout in payment confirmation produces the same compensation outcome as HTTP 502.
- Trace identifiers are present in requests that require correlation; when absent, the system
  creates a trace identifier before returning the response.
