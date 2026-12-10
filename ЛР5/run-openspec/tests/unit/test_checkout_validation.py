from decimal import Decimal

import pytest

from src.application.checkout_validation import (
    CheckoutValidationError,
    prepare_checkout,
)


def test_prepare_checkout_calculates_exact_total():
    checkout = prepare_checkout(
        " buyer-1 ",
        [
            {"itemId": "item-1", "quantity": 3, "price": Decimal("0.10")},
            {"itemId": "item-2", "quantity": 2, "price": Decimal("1245.00")},
        ],
    )

    assert checkout.buyer_id == "buyer-1"
    assert checkout.total_amount == Decimal("2490.30")
    assert checkout.items[0].line_total == Decimal("0.30")


@pytest.mark.parametrize(
    ("buyer_id", "items"),
    [
        ("buyer-1", []),
        ("buyer-1", [{"itemId": "item-1", "quantity": 0, "price": "1.00"}]),
        ("buyer-1", [{"itemId": "item-1", "quantity": -1, "price": "1.00"}]),
        ("buyer-1", [{"itemId": "item-1", "quantity": True, "price": "1.00"}]),
        ("buyer-1", [{"itemId": "item-1", "quantity": 1, "price": "0.001"}]),
        ("buyer-1", [{"itemId": "item-1", "quantity": 1, "price": "-1.00"}]),
        ("buyer-1", [{"itemId": "item-1", "quantity": 2, "price": "9999999999.99"}]),
        ("", [{"itemId": "item-1", "quantity": 1, "price": "1.00"}]),
    ],
)
def test_prepare_checkout_rejects_invalid_input(buyer_id, items):
    with pytest.raises(CheckoutValidationError):
        prepare_checkout(buyer_id, items)
