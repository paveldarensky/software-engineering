import pytest


@pytest.mark.parametrize(
    ("payment_status", "title", "problem_type"),
    [
        (409, "Payment Conflict", "https://example.com/problems/conflict"),
        (502, "Payment Gateway Failure", "https://example.com/problems/gateway"),
    ],
)
def test_payment_error_is_returned_as_problem_details_and_order_cancelled(
    client,
    repository,
    payment_server,
    payment_status,
    title,
    problem_type,
):
    payment_server.respond_with(
        payment_status,
        {
            "type": problem_type,
            "title": title,
            "status": payment_status,
            "detail": "Payment service rejected the attempt.",
            "traceId": f"payment-trace-{payment_status}",
        },
    )

    response = client.post(
        "/v1/orders",
        json={
            "buyerId": "buyer-1",
            "items": [{"itemId": "item-1", "quantity": 1, "price": 12.50}],
        },
        headers={"traceId": "order-trace"},
    )

    assert response.status_code == payment_status
    assert response.content_type == "application/problem+json"
    body = response.get_json()
    assert body == {
        "type": problem_type,
        "title": title,
        "status": payment_status,
        "detail": "Payment service rejected the attempt.",
        "traceId": f"payment-trace-{payment_status}",
    }
    assert repository.get_by_trace_id("order-trace").status.value == "CANCELLED"


def test_payment_timeout_returns_502_and_uses_order_trace_id(
    client,
    repository,
    payment_server,
):
    payment_server.delay_seconds = 0.5

    response = client.post(
        "/v1/orders",
        json={
            "buyerId": "buyer-1",
            "items": [{"itemId": "item-1", "quantity": 1, "price": 12.50}],
        },
        headers={"traceId": "timeout-order-trace"},
    )

    assert response.status_code == 502
    assert response.content_type == "application/problem+json"
    body = response.get_json()
    assert body["type"] == "https://example.com/problems/payment-unavailable"
    assert body["title"] == "Payment Service Unavailable"
    assert body["status"] == 502
    assert "Timed out" in body["detail"]
    assert body["traceId"] == "timeout-order-trace"
    assert repository.get_by_trace_id("timeout-order-trace").status.value == "CANCELLED"
