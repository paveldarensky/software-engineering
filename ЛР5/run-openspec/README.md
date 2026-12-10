# Order Checkout Service

Flask service that creates an order in PostgreSQL and synchronously requests
payment from the mock payment service.

## Requirements and setup

Python 3.11+ and PostgreSQL are required. Install the service and test
dependencies:

```bash
python -m pip install -e ".[test]"
```

Configure PostgreSQL and the payment mock:

```bash
export ORDER_CHECKOUT_DATABASE_URL='postgresql://user:password@localhost:5432/orders'
export PAYMENT_SERVICE_URL='http://localhost:5001'
```

Apply the SQL migration, then run Flask:

```bash
python -m src.infrastructure.db.migrate
flask --app src.api.app:create_app run
```

## Checkout contract

`POST /v1/orders` accepts a JSON object with `buyerId` and a non-empty `items`
array. Each item has a non-empty `itemId`, a positive integer `quantity`, and a
positive `price` with at most two fractional digits. Invalid input returns HTTP
400 Problem Details before the database or payment service is contacted.

```json
{
  "buyerId": "buyer-1",
  "items": [
    {"itemId": "item-1", "quantity": 2, "price": 1245.00}
  ]
}
```

The service computes the amount using exact decimal arithmetic and submits
`POST /v1/payments` with:

```http
Idempotency-Key: checkout-{orderId}-attempt-1
```

```json
{
  "orderId": "ord-10452",
  "amount": {"value": 2490.00, "currency": "RUB"}
}
```

On payment HTTP 201 with `status: "SUCCEEDED"`, the service returns HTTP 201
with `orderId`, `status: "PAID"`, `paymentId`, and a two-decimal `totalAmount`.
Payment HTTP 409 is returned as 409; HTTP 502 and connection timeouts are
returned as 502. Failed payment attempts persist the order as `CANCELLED`.
Payment errors use `application/problem+json` with `type`, `title`, `status`,
`detail`, and `traceId`. An upstream trace ID is preserved; a timeout uses the
incoming `traceId` or the service-generated one.

The OpenAPI contract is in [openapi.yaml](./openapi.yaml).

## Tests

```bash
python -m pytest
```

The tests use a local HTTP payment mock and a SQLite repository fixture so they
do not require running PostgreSQL. The production repository and migration use
PostgreSQL and psycopg.
