import pytest


@pytest.mark.parametrize(
    "payload",
    [
        {"buyerId": "buyer-1", "items": []},
        {
            "buyerId": "buyer-1",
            "items": [{"itemId": "item-1", "quantity": 0, "price": "10.00"}],
        },
        {
            "buyerId": "buyer-1",
            "items": [{"itemId": "item-1", "quantity": -1, "price": "10.00"}],
        },
    ],
)
def test_invalid_checkout_has_no_side_effects(client, payment, repository, payload):
    payment.outcome = "SUCCEEDED"

    response = client.post(
        "/v1/orders",
        json=payload,
        headers={"traceId": "trace-invalid"},
    )

    assert response.status_code == 400
    body = response.get_json()
    assert body["status"] == 400
    assert body["traceId"] == "trace-invalid"
    assert set(("type", "title", "status", "detail", "traceId")).issubset(body)
    assert repository.get_by_trace_id("trace-invalid") is None
