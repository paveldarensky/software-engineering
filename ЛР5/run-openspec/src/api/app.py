import json
import os
from decimal import Decimal

from flask import Flask
from flask.json.provider import DefaultJSONProvider

from src.api.orders_controller import create_orders_blueprint
from src.application.order_checkout_service import OrderCheckoutService
from src.infrastructure.db.order_repository import PostgresOrderRepository
from src.infrastructure.payments.payment_client import HttpPaymentClient


class DecimalJSONProvider(DefaultJSONProvider):
    def loads(self, value, **kwargs):
        kwargs.setdefault("parse_float", Decimal)
        return json.loads(value, **kwargs)


def create_app(repository=None, payment_client=None, config=None):
    app = Flask(__name__)
    app.json = DecimalJSONProvider(app)
    if config:
        app.config.update(config)

    if repository is None:
        repository = PostgresOrderRepository(
            app.config.get("ORDER_CHECKOUT_DATABASE_URL")
            or os.environ.get("ORDER_CHECKOUT_DATABASE_URL", "")
        )
    if payment_client is None:
        payment_client = HttpPaymentClient(
            app.config.get("PAYMENT_SERVICE_URL")
            or os.environ.get("PAYMENT_SERVICE_URL", "http://localhost:5001"),
            timeout_seconds=float(app.config.get("PAYMENT_TIMEOUT_SECONDS", 3.0)),
        )

    app.extensions["order_repository"] = repository
    app.extensions["payment_client"] = payment_client
    app.register_blueprint(
        create_orders_blueprint(OrderCheckoutService(repository, payment_client))
    )
    return app
