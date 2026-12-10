from decimal import Decimal


def test_checkout_sends_idempotent_payment_and_persists_paid_order(
    client,
    repository,
    payment_server,
):
    response = client.post(
        "/v1/orders",
        json={
            "buyerId": "buyer-1",
            "items": [
                {"itemId": "item-1", "quantity": 2, "price": 1245.00},
                {"itemId": "item-2", "quantity": 3, "price": 0.1},
            ],
        },
        headers={"traceId": "trace-success"},
    )

    assert response.status_code == 201
    body = response.get_json()
    assert body == {
        "orderId": body["orderId"],
        "status": "PAID",
        "paymentId": "pay-1",
        "totalAmount": "2490.30",
    }

    order = repository.get(body["orderId"])
    assert order.status.value == "PAID"
    assert order.payment_id == "pay-1"
    assert order.total_amount == Decimal("2490.30")
    assert order.trace_id == "trace-success"

    assert len(payment_server.requests) == 1
    payment_request = payment_server.requests[0]
    assert payment_request["path"] == "/v1/payments"
    assert payment_request["headers"]["idempotency-key"] == (
        f"checkout-{body['orderId']}-attempt-1"
    )
    assert payment_request["headers"]["traceid"] == "trace-success"
    assert payment_request["body"]["orderId"] == body["orderId"]
    assert Decimal(str(payment_request["body"]["amount"]["value"])) == Decimal("2490.30")
    assert payment_request["body"]["amount"]["currency"] == "RUB"
