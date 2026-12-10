import socket

import pytest

from src.infrastructure.payments.payment_client import HttpPaymentClient, PaymentError


@pytest.mark.parametrize("network_error", [ConnectionResetError("reset"), socket.timeout()])
def test_network_errors_are_mapped_to_gateway_failure(monkeypatch, network_error):
    def fail_request(*args, **kwargs):
        raise network_error

    monkeypatch.setattr(
        "src.infrastructure.payments.payment_client.request.urlopen",
        fail_request,
    )

    with pytest.raises(PaymentError) as raised:
        HttpPaymentClient("http://payments").charge("ord-1", 1, "trace-1")

    assert raised.value.status == 502


def test_invalid_upstream_problem_fields_use_safe_defaults():
    with pytest.raises(PaymentError) as raised:
        HttpPaymentClient._raise_payment_error(
            409,
            b'{"type":null,"title":3,"detail":false,"traceId":4}',
        )

    assert raised.value.status == 409
    assert raised.value.title == "Payment Conflict"
    assert raised.value.detail == "The payment service reported an idempotency conflict."
    assert raised.value.trace_id is None
    assert raised.value.problem_type == "https://example.com/problems/payment-conflict"
