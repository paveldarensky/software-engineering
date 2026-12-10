def test_successful_checkout_is_paid_and_persisted(client, payment, repository):
    payment.outcome = "SUCCEEDED"

    response = client.post(
        "/v1/orders",
        json={
            "buyerId": "buyer-1",
            "items": [{"itemId": "item-1", "quantity": 2, "price": "1245.00"}],
        },
        headers={"traceId": "trace-success"},
    )

    assert response.status_code == 201
    body = response.get_json()
    assert body["orderId"]
    assert body["status"] == "PAID"
    assert body["paymentId"] == f"pay-{body['orderId']}"
    assert body["totalAmount"] == "2490.00"

    order = repository.get_by_trace_id("trace-success")
    assert order.status == "PAID"
    assert order.payment_id == body["paymentId"]
    assert format(order.total_amount, ".2f") == "2490.00"
