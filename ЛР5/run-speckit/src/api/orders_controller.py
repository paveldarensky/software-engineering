from flask import Blueprint, request

from src.api.problem_details import problem_detail
from src.application.order_checkout_service import (
    CheckoutValidationError,
    OrderCheckoutService,
)


def create_orders_blueprint(repository, payment):
    blueprint = Blueprint("orders", __name__)
    service = OrderCheckoutService(repository, payment)

    @blueprint.post("/v1/orders")
    def create_order():
        trace_id = request.headers.get("traceId") or f"trace-{__import__('uuid').uuid4().hex}"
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
            order, status = service.checkout(
                buyer_id=payload.get("buyerId"),
                item_inputs=payload.get("items"),
                trace_id=trace_id,
                currency=payload.get("currency", "RUB"),
            )
        except CheckoutValidationError as error:
            return problem_detail(
                400,
                "Invalid Checkout",
                str(error),
                trace_id,
                "https://example.com/problems/invalid-checkout",
            )

        if status != 201:
            title = "Payment Conflict" if status == 409 else "Payment Service Unavailable"
            problem_type = (
                "https://example.com/problems/payment-conflict"
                if status == 409
                else "https://example.com/problems/payment-unavailable"
            )
            outcome_detail = (
                "Платёжный сервис сообщил о конфликте идемпотентности."
                if status == 409
                else "Платёжный сервис недоступен или не ответил вовремя."
            )
            return problem_detail(status, title, outcome_detail, trace_id, problem_type)

        return {
            "orderId": order.order_id,
            "status": "PAID",
            "paymentId": order.payment_id,
            "totalAmount": format(order.total_amount, ".2f"),
        }, 201

    return blueprint
