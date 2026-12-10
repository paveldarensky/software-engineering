from flask import Flask

from src.api.orders_controller import create_orders_blueprint
from src.infrastructure.db.order_repository import SQLiteOrderRepository
from src.infrastructure.payments.mock_payment_service import MockPaymentService


def create_app(repository=None, payment=None):
    app = Flask(__name__)
    repository = repository or SQLiteOrderRepository(":memory:")
    payment = payment or MockPaymentService()
    app.extensions["repository"] = repository
    app.extensions["payment"] = payment
    app.register_blueprint(create_orders_blueprint(repository, payment))
    return app
