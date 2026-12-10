# Data Model: Order Checkout

## Order

| Field | Type | Rules |
|---|---|---|
| order_id | String | Unique, generated before payment |
| buyer_id | String | Required |
| status | Enum | `PENDING`, `PAID`, or `CANCELLED` |
| total_amount | Fixed decimal | Greater than zero, exactly two decimal places |
| currency | String | Required, default `RUB` |
| payment_id | String | Required only when status is `PAID` |
| trace_id | String | Required for correlated requests |
| created_at | Timestamp | Set on creation |
| updated_at | Timestamp | Updated on every state change |

## Order Item

| Field | Type | Rules |
|---|---|---|
| item_id | String | Required |
| quantity | Integer | Greater than zero |
| unit_price | Fixed decimal | Greater than zero |
| line_total | Fixed decimal | Quantity multiplied by unit price, exactly two decimals |

## Payment Attempt

| Field | Type | Rules |
|---|---|---|
| order_id | String | Required foreign key |
| attempt | Integer | Starts at 1 and increments for retries |
| idempotency_key | String | `checkout-{orderId}-attempt-{attempt}` |
| amount | Fixed decimal | Equal to order total |
| currency | String | Equal to order currency |
| outcome | Enum | `SUCCEEDED`, `CONFLICT`, `GATEWAY_FAILURE`, or `TIMEOUT` |
| payment_id | String | Required for `SUCCEEDED` |

## Relationships

- An Order has one or more Order Items.
- An Order has one or more Payment Attempts.
- The first successful Payment Attempt establishes the order's `payment_id`.

## State Transitions

```text
PENDING -> PAID
PENDING -> CANCELLED
```

Invalid input creates no order or payment attempt. A paid order must not transition back to
`PENDING` or `CANCELLED`. A cancelled order must not transition to `PAID`.
