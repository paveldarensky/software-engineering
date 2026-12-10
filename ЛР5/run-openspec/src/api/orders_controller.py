from uuid import uuid4

from flask import Blueprint, request

from src.api.problem_details import problem_detail
from src.application.checkout_validation import CheckoutValidationError
from src.infrastructure.payments.payment_client import PaymentError


def create_orders_blueprint(checkout_service):
    blueprint = Blueprint("orders", __name__)

    @blueprint.post("/v1/orders")
    def create_order():
        trace_id = request.headers.get("traceId") or f"trace-{uuid4().hex}"
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return problem_detail(
                400,
                "Invalid Checkout",
                "Request body must be a JSON object.",
                trace_id,
                "https://example.com/problems/invalid-checkout",
            )

        try:
            order = checkout_service.checkout(
                payload.get("buyerId"),
                payload.get("items"),
                trace_id,
            )
        except CheckoutValidationError as exception:
            return problem_detail(
                400,
                "Invalid Checkout",
                str(exception),
                trace_id,
                "https://example.com/problems/invalid-checkout",
            )
        except PaymentError as exception:
            return problem_detail(
                exception.status,
                exception.title,
                exception.detail,
                exception.trace_id or trace_id,
                exception.problem_type or "about:blank",
            )

        return {
            "orderId": order.order_id,
            "status": order.status.value,
            "paymentId": order.payment_id,
            "totalAmount": format(order.total_amount, ".2f"),
        }, 201

    return blueprint
