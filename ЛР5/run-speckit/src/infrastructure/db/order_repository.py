import sqlite3
from decimal import Decimal
from typing import Iterable

from src.domain.models import Order, OrderItem, OrderStatus


class SQLiteOrderRepository:
    def __init__(self, database_path: str = ":memory:"):
        self.connection = sqlite3.connect(database_path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self._create_schema()

    def _create_schema(self):
        self.connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                buyer_id TEXT NOT NULL,
                status TEXT NOT NULL,
                total_amount TEXT NOT NULL,
                currency TEXT NOT NULL,
                payment_id TEXT,
                trace_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS order_items (
                order_id TEXT NOT NULL,
                item_id TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                unit_price TEXT NOT NULL,
                line_total TEXT NOT NULL,
                FOREIGN KEY(order_id) REFERENCES orders(order_id)
            );

            CREATE TABLE IF NOT EXISTS payment_attempts (
                order_id TEXT NOT NULL,
                attempt INTEGER NOT NULL,
                idempotency_key TEXT NOT NULL,
                amount TEXT NOT NULL,
                currency TEXT NOT NULL,
                outcome TEXT NOT NULL,
                payment_id TEXT,
                PRIMARY KEY(order_id, attempt),
                FOREIGN KEY(order_id) REFERENCES orders(order_id)
            );
            """
        )
        self.connection.commit()

    def create(
        self,
        order: Order,
        items: Iterable[OrderItem],
    ) -> Order:
        with self.connection:
            self.connection.execute(
                """
                INSERT INTO orders (
                    order_id, buyer_id, status, total_amount, currency,
                    payment_id, trace_id, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))
                """,
                (
                    order.order_id,
                    order.buyer_id,
                    order.status,
                    format(order.total_amount, ".2f"),
                    order.currency,
                    order.payment_id,
                    order.trace_id,
                ),
            )
            for item in items:
                self.connection.execute(
                    """
                    INSERT INTO order_items (
                        order_id, item_id, quantity, unit_price, line_total
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        order.order_id,
                        item.item_id,
                        item.quantity,
                        format(item.unit_price, ".2f"),
                        format(item.line_total, ".2f"),
                    ),
                )
        return order

    def mark_paid(self, order_id: str, payment_id: str) -> Order:
        with self.connection:
            row = self.connection.execute(
                "SELECT * FROM orders WHERE order_id = ?",
                (order_id,),
            ).fetchone()
            if row is None:
                raise KeyError(order_id)
            if row["status"] == OrderStatus.CANCELLED:
                raise ValueError("a cancelled order cannot become paid")
            self.connection.execute(
                """
                UPDATE orders
                SET status = ?, payment_id = ?, updated_at = datetime('now')
                WHERE order_id = ?
                """,
                (OrderStatus.PAID, payment_id, order_id),
            )
        return self.get(order_id)

    def cancel(self, order_id: str) -> Order:
        with self.connection:
            row = self.connection.execute(
                "SELECT * FROM orders WHERE order_id = ?",
                (order_id,),
            ).fetchone()
            if row is None:
                raise KeyError(order_id)
            if row["status"] == OrderStatus.PAID:
                raise ValueError("a paid order cannot be cancelled")
            self.connection.execute(
                """
                UPDATE orders
                SET status = ?, updated_at = datetime('now')
                WHERE order_id = ?
                """,
                (OrderStatus.CANCELLED, order_id),
            )
        return self.get(order_id)

    def record_payment_attempt(
        self,
        order_id: str,
        attempt: int,
        idempotency_key: str,
        amount: Decimal,
        currency: str,
        outcome: str,
        payment_id: str = None,
    ):
        with self.connection:
            self.connection.execute(
                """
                INSERT OR REPLACE INTO payment_attempts (
                    order_id, attempt, idempotency_key, amount, currency, outcome, payment_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    order_id,
                    attempt,
                    idempotency_key,
                    format(amount, ".2f"),
                    currency,
                    outcome,
                    payment_id,
                ),
            )

    def get(self, order_id: str) -> Order:
        row = self.connection.execute(
            "SELECT * FROM orders WHERE order_id = ?",
            (order_id,),
        ).fetchone()
        if row is None:
            raise KeyError(order_id)
        return self._to_order(row)

    def get_by_trace_id(self, trace_id: str):
        row = self.connection.execute(
            "SELECT * FROM orders WHERE trace_id = ?",
            (trace_id,),
        ).fetchone()
        if row is None:
            return None
        return self._to_order(row)

    def _to_order(self, row) -> Order:
        item_rows = self.connection.execute(
            "SELECT * FROM order_items WHERE order_id = ?",
            (row["order_id"],),
        ).fetchall()
        items = [
            OrderItem(
                item_id=item["item_id"],
                quantity=item["quantity"],
                unit_price=Decimal(item["unit_price"]),
            )
            for item in item_rows
        ]
        return Order(
            order_id=row["order_id"],
            buyer_id=row["buyer_id"],
            status=OrderStatus(row["status"]),
            total_amount=Decimal(row["total_amount"]),
            currency=row["currency"],
            payment_id=row["payment_id"],
            trace_id=row["trace_id"],
            items=items,
        )

    def close(self):
        self.connection.close()
