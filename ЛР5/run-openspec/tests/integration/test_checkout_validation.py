import pytest


@pytest.mark.parametrize(
    "items",
    [
        [],
        [{"itemId": "item-1", "quantity": 0, "price": 1.00}],
        [{"itemId": "item-1", "quantity": -1, "price": 1.00}],
        [{"itemId": "item-1", "quantity": 1, "price": 0.001}],
    ],
)
def test_invalid_checkout_returns_problem_without_database_or_payment_side_effects(
    client,
    repository,
    payment_server,
    items,
):
    trace_id = f"invalid-{len(payment_server.requests)}-{str(items)}"
    response = client.post(
        "/v1/orders",
        json={"buyerId": "buyer-1", "items": items},
        headers={"traceId": trace_id},
    )

    assert response.status_code == 400
    assert response.content_type == "application/problem+json"
    body = response.get_json()
    assert body["status"] == 400
    assert body["traceId"] == trace_id
    assert {"type", "title", "detail"}.issubset(body)
    assert repository.get_by_trace_id(trace_id) is None
    assert payment_server.requests == []
