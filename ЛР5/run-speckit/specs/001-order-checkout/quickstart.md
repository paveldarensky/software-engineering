# Quickstart: Order Checkout

## Prerequisites

- Python 3.11 or newer
- pytest
- Flask and the selected HTTP/database dependencies
- Isolated SQLite test configuration

## Validation Scenarios

1. Run the checkout success test with a mock payment response of HTTP 201 and `SUCCEEDED`.
   Verify HTTP 201, `PAID` status, payment identifier, exact total, and persisted order state.

2. Run the empty-items test. Verify HTTP 400, RFC 7807 error fields, no payment call, and no
   persisted order.

3. Run the non-positive-quantity test. Verify the same no-side-effect result as empty-items.

4. Run the HTTP 409 mock test. Verify HTTP 409, `CANCELLED` status, and preserved `traceId`.

5. Run the HTTP 502 mock test. Verify HTTP 502, `CANCELLED` status, and preserved `traceId`.

6. Run the timeout mock test. Verify the same compensation and HTTP 502 result as gateway failure.

7. Run the `Idempotency-Key` contract test. Verify a non-empty key of
   `checkout-{orderId}-attempt-1` for the first payment attempt.

## Commands

```bash
pytest tests/contract tests/unit tests/integration
```

## References

- [Feature specification](./spec.md)
- [Data model](./data-model.md)
- [OpenAPI contract](./contracts/openapi.yaml)
