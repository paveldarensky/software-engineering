# Spec Delta

## Purpose

Capability `orders` lets a buyer create an order and receive its confirmed payment outcome through a single checkout request. It defines durable order state, the payment-service contract, and client-visible validation and payment errors.

## ADDED Requirements

### Requirement: Create and pay an order
The service MUST accept a valid checkout request and return the created order with its calculated total and successful payment details when payment succeeds.

#### Scenario: Successful checkout
- **WHEN** a buyer submits `POST /v1/orders` with a non-empty `items` array, positive item prices and quantities greater than zero, and the payment service returns HTTP 201 with `status: "SUCCEEDED"`
- **THEN** the service returns HTTP 201 with `orderId`, `status: "PAID"`, `paymentId`, and the correctly calculated `totalAmount`

### Requirement: Persist the order payment outcome
The service MUST persist the order's final payment outcome, payment identifier when available, and exact total amount using two decimal places and a `NUMERIC(12,2)` database representation.

#### Scenario: Persist a paid order
- **WHEN** checkout completes successfully
- **THEN** the `orders` table contains the order with status `PAID`, its `payment_id`, and its exact `total_amount`

#### Scenario: Persist a cancelled order after payment failure
- **WHEN** the payment service returns HTTP 409 or HTTP 502, or the payment connection times out
- **THEN** the order is persisted with status `CANCELLED`

### Requirement: Send an idempotent payment request
The service MUST call the payment service at `POST /v1/payments` with the order identifier, calculated amount in RUB, and a non-empty `Idempotency-Key` uniquely associated with that order's checkout attempt.

#### Scenario: Payment request uses the checkout key
- **WHEN** the service submits payment for an order
- **THEN** it sends `Idempotency-Key: checkout-{orderId}-attempt-1` and a JSON body containing `orderId` and `amount.value` and `amount.currency`

### Requirement: Report payment conflicts and gateway failures
The service MUST propagate payment conflict and gateway failure outcomes to the client using RFC 7807 Problem Details with `type`, `title`, `status`, `detail`, and the originating `traceId`.

#### Scenario: Payment service reports an idempotency conflict
- **WHEN** `POST /v1/payments` returns HTTP 409
- **THEN** the service returns HTTP 409 with an RFC 7807 response containing the payment error detail and `traceId`

#### Scenario: Payment service is unavailable or times out
- **WHEN** `POST /v1/payments` returns HTTP 502 or the connection times out
- **THEN** the service returns HTTP 502 with an RFC 7807 response containing the payment error detail and `traceId`

### Requirement: Validate checkout input before side effects
The service MUST reject checkout requests with no items, any item whose quantity is less than or equal to zero, or any item price with more than two fractional digits before creating an order or contacting the payment service.

#### Scenario: Empty item list
- **WHEN** a client submits `POST /v1/orders` with an empty `items` array
- **THEN** the service returns HTTP 400 in RFC 7807 format without writing an order or calling the payment service

#### Scenario: Non-positive item quantity
- **WHEN** a client submits `POST /v1/orders` with an item whose quantity is less than or equal to zero
- **THEN** the service returns HTTP 400 in RFC 7807 format without writing an order or calling the payment service

#### Scenario: Price has more than two fractional digits
- **WHEN** a client submits `POST /v1/orders` with an item price that has more than two fractional digits
- **THEN** the service returns HTTP 400 in RFC 7807 format without writing an order or calling the payment service
