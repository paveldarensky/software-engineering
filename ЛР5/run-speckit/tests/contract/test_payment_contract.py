import pytest

from src.infrastructure.payments.mock_payment_service import MockPaymentService


@pytest.mark.parametrize(
    ("outcome", "status"),
    [
        ("CONFLICT", 409),
        ("GATEWAY_FAILURE", 502),
        ("TIMEOUT", 502),
        ("SUCCEEDED", 201),
    ],
)
def test_payment_contract_outcomes(outcome, status):
    service = MockPaymentService(outcome)
    result = service.initiate("ord-10452", "2490.00", "RUB")

    assert result.status == outcome
    assert result.http_status == status
    if outcome == "SUCCEEDED":
        assert result.payment_id
    assert result.idempotency_key == "checkout-ord-10452-attempt-1"


def test_payment_retries_use_attempt_specific_idempotency_keys():
    service = MockPaymentService("SUCCEEDED")

    first = service.initiate("ord-10452", "2490.00", "RUB", attempt=1)
    retry = service.initiate("ord-10452", "2490.00", "RUB", attempt=2)

    assert first.idempotency_key == "checkout-ord-10452-attempt-1"
    assert retry.idempotency_key == "checkout-ord-10452-attempt-2"
