from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from src.domain.models import OrderItem

MAX_TOTAL_CENTS = 999_999_999_999
MAX_TOTAL = Decimal("9999999999.99")


class CheckoutValidationError(ValueError):
    pass


@dataclass(frozen=True)
class PreparedCheckout:
    buyer_id: str
    items: tuple[OrderItem, ...]
    total_amount: Decimal


def prepare_checkout(buyer_id: Any, item_inputs: Any) -> PreparedCheckout:
    if not isinstance(buyer_id, str) or not buyer_id.strip():
        raise CheckoutValidationError("buyerId must be a non-empty string")
    if not isinstance(item_inputs, list) or not item_inputs:
        raise CheckoutValidationError("items must contain at least one item")

    items: list[OrderItem] = []
    total_cents = 0
    for position, item in enumerate(item_inputs):
        if not isinstance(item, dict):
            raise CheckoutValidationError(f"items[{position}] must be an object")

        item_id = item.get("itemId")
        if not isinstance(item_id, str) or not item_id.strip():
            raise CheckoutValidationError(f"items[{position}].itemId is required")

        quantity = item.get("quantity")
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
            raise CheckoutValidationError(
                f"items[{position}].quantity must be a positive integer"
            )

        raw_price = item.get("price")
        if isinstance(raw_price, bool) or not isinstance(raw_price, (str, int, float, Decimal)):
            raise CheckoutValidationError(f"items[{position}].price must be a positive decimal")
        try:
            unit_price = Decimal(str(raw_price))
        except InvalidOperation as error:
            raise CheckoutValidationError(
                f"items[{position}].price must be a positive decimal"
            ) from error
        if not unit_price.is_finite() or unit_price <= 0:
            raise CheckoutValidationError(f"items[{position}].price must be positive")
        if unit_price.as_tuple().exponent < -2:
            raise CheckoutValidationError(
                f"items[{position}].price may have at most two fractional digits"
            )
        if unit_price > MAX_TOTAL:
            raise CheckoutValidationError("totalAmount exceeds NUMERIC(12,2)")

        unit_price_cents = int(unit_price * 100)
        line_total_cents = unit_price_cents * quantity
        if line_total_cents > MAX_TOTAL_CENTS - total_cents:
            raise CheckoutValidationError("totalAmount exceeds NUMERIC(12,2)")

        total_cents += line_total_cents
        items.append(
            OrderItem(
                item_id=item_id,
                quantity=quantity,
                unit_price=Decimal(unit_price_cents).scaleb(-2),
            )
        )

    return PreparedCheckout(
        buyer_id=buyer_id.strip(),
        items=tuple(items),
        total_amount=Decimal(total_cents).scaleb(-2),
    )
