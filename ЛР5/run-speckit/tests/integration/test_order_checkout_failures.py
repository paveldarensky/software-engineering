def valid_checkout():
    return {
        "buyerId": "buyer-1",
        "items": [{"itemId": "item-1", "quantity": 2, "price": "1245.00"}],
    }


def test_payment_conflict_returns_409_and_cancels_order(client, payment, repository):
    payment.outcome = "CONFLICT"

    response = client.post(
        "/v1/orders",
        json=valid_checkout(),
        headers={"traceId": "trace-409"},
    )

    assert response.status_code == 409
    body = response.get_json()
    assert body["type"].startswith("https://")
    assert body["title"]
    assert body["status"] == 409
    assert body["detail"]
    assert body["traceId"] == "trace-409"
    order = repository.get_by_trace_id("trace-409")
    assert order.status == "CANCELLED"


def test_payment_gateway_failure_returns_502_and_cancels_order(client, payment, repository):
    payment.outcome = "GATEWAY_FAILURE"

    response = client.post(
        "/v1/orders",
        json=valid_checkout(),
        headers={"traceId": "trace-502"},
    )

    assert response.status_code == 502
    body = response.get_json()
    assert body["status"] == 502
    assert body["traceId"] == "trace-502"
    order = repository.get_by_trace_id("trace-502")
    assert order.status == "CANCELLED"


def test_payment_timeout_returns_502_and_cancels_order(client, payment, repository):
    payment.outcome = "TIMEOUT"

    response = client.post(
        "/v1/orders",
        json=valid_checkout(),
        headers={"traceId": "trace-timeout"},
    )

    assert response.status_code == 502
    assert response.get_json()["traceId"] == "trace-timeout"
    assert repository.get_by_trace_id("trace-timeout").status == "CANCELLED"
