"""
In-Memory Database & HATEOAS Hypermedia Link Generator
"""

from datetime import datetime, timezone
import threading
from typing import Any, Dict, List, Optional
from app.models import HATEOASLink, OrderResponse, OrderStatus


def build_hateoas_links(order_id: int, status: OrderStatus) -> Dict[str, HATEOASLink]:
    """
    Generate dynamic hypermedia controls (HATEOAS) depending on order state.
    Adheres to Richardson Maturity Model Level 3.
    """
    links: Dict[str, HATEOASLink] = {
        "self": HATEOASLink(
            href=f"/api/v1/orders/{order_id}",
            method="GET",
            title="Retrieve details of this order"
        ),
        "collection": HATEOASLink(
            href="/api/v1/orders",
            method="GET",
            title="List all orders"
        )
    }

    if status == OrderStatus.CREATED:
        links["pay"] = HATEOASLink(
            href=f"/api/v1/orders/{order_id}/pay",
            method="POST",
            title="Submit payment for this order"
        )
        links["cancel"] = HATEOASLink(
            href=f"/api/v1/orders/{order_id}/cancel",
            method="POST",
            title="Cancel this order"
        )
        links["update"] = HATEOASLink(
            href=f"/api/v1/orders/{order_id}",
            method="PUT",
            title="Update order items or customer details"
        )
        links["delete"] = HATEOASLink(
            href=f"/api/v1/orders/{order_id}",
            method="DELETE",
            title="Delete this pending order"
        )
    elif status == OrderStatus.PAID:
        links["ship"] = HATEOASLink(
            href=f"/api/v1/orders/{order_id}/ship",
            method="POST",
            title="Dispatch/ship this paid order"
        )
        links["cancel"] = HATEOASLink(
            href=f"/api/v1/orders/{order_id}/cancel",
            method="POST",
            title="Cancel order and request refund"
        )
    elif status == OrderStatus.SHIPPED:
        # Shipped order is in final execution state; no further modifications allowed
        pass
    elif status == OrderStatus.CANCELLED:
        links["delete"] = HATEOASLink(
            href=f"/api/v1/orders/{order_id}",
            method="DELETE",
            title="Delete cancelled order record"
        )

    return links


class OrderDatabase:
    """Thread-safe simulated in-memory order repository."""

    def __init__(self):
        self._lock = threading.RLock()
        self._orders: Dict[int, Dict[str, Any]] = {}
        self._next_id: int = 103
        self.reset()

    def reset(self):
        """Reset database to initial seeded state (including order 101 and 102)."""
        with self._lock:
            self._orders = {
                101: {
                    "id": 101,
                    "customer_name": "Alice Smith",
                    "items": [{"name": "USB-C Hub", "quantity": 2, "price": 35.0}],
                    "total_amount": 70.0,
                    "status": OrderStatus.PAID,
                    "created_at": "2026-11-17T08:00:00Z",
                },
                102: {
                    "id": 102,
                    "customer_name": "John Doe",
                    "items": [{"name": "Mechanical Keyboard", "quantity": 1, "price": 120.0}],
                    "total_amount": 120.0,
                    "status": OrderStatus.CREATED,
                    "created_at": "2026-11-17T08:30:00Z",
                },
            }
            self._next_id = 103

    def get_all(self) -> List[OrderResponse]:
        with self._lock:
            result = []
            for o in self._orders.values():
                links = build_hateoas_links(o["id"], o["status"])
                result.append(OrderResponse(**o, _links=links))
            return result

    def get_by_id(self, order_id: int) -> Optional[OrderResponse]:
        with self._lock:
            order = self._orders.get(order_id)
            if not order:
                return None
            links = build_hateoas_links(order_id, order["status"])
            return OrderResponse(**order, _links=links)

    def create(self, customer_name: str, items: List[dict]) -> OrderResponse:
        with self._lock:
            order_id = self._next_id
            self._next_id += 1
            total_amount = sum(item["price"] * item["quantity"] for item in items)
            now_str = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

            order_data = {
                "id": order_id,
                "customer_name": customer_name,
                "items": items,
                "total_amount": round(total_amount, 2),
                "status": OrderStatus.CREATED,
                "created_at": now_str,
            }
            self._orders[order_id] = order_data
            links = build_hateoas_links(order_id, OrderStatus.CREATED)
            return OrderResponse(**order_data, _links=links)

    def update(
        self, order_id: int, customer_name: Optional[str], items: Optional[List[dict]]
    ) -> Optional[OrderResponse]:
        with self._lock:
            order = self._orders.get(order_id)
            if not order:
                return None
            if customer_name is not None:
                order["customer_name"] = customer_name
            if items is not None:
                order["items"] = items
                order["total_amount"] = round(
                    sum(item["price"] * item["quantity"] for item in items), 2
                )
            links = build_hateoas_links(order_id, order["status"])
            return OrderResponse(**order, _links=links)

    def update_status(self, order_id: int, new_status: OrderStatus) -> Optional[OrderResponse]:
        with self._lock:
            order = self._orders.get(order_id)
            if not order:
                return None
            order["status"] = new_status
            links = build_hateoas_links(order_id, new_status)
            return OrderResponse(**order, _links=links)

    def delete(self, order_id: int) -> bool:
        with self._lock:
            if order_id in self._orders:
                del self._orders[order_id]
                return True
            return False


# Global singleton instance
db = OrderDatabase()

