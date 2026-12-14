# This module contains the OrderTracker class, which encapsulates the core
# business logic for managing orders.

class OrderNotFoundError(ValueError):
    """Raised when an operation requires an order that does not exist."""


class OrderTracker:
    """
    Manages customer orders, providing functionalities to add, update,
    and retrieve order information.
    """
    def __init__(self, storage):
        required_methods = ['save_order', 'get_order', 'get_all_orders']
        for method in required_methods:
            if not hasattr(storage, method) or not callable(
                getattr(storage, method)
            ):
                raise TypeError(
                    "Storage object must implement a callable "
                    f"'{method}' method."
                )
        self.storage = storage

    def add_order(
        self,
        order_id: str,
        item_name: str,
        quantity: int,
        customer_id: str,
        status: str = "pending",
    ):
        """Validate, save, and return a new order; status defaults to pending.

        Raise ValueError for invalid fields or an existing order ID.
        """
        text_fields = {
            "order_id": order_id,
            "item_name": item_name,
            "customer_id": customer_id,
        }
        for field, value in text_fields.items():
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a non-empty string.")

        # Booleans are integers in Python, but aren't valid quantities.
        if (
            isinstance(quantity, bool)
            or not isinstance(quantity, int)
            or quantity <= 0
        ):
            raise ValueError("Quantity must be a positive integer.")

        if not isinstance(status, str) or status not in (
            "pending", "processing", "shipped"
        ):
            raise ValueError("status must be pending, processing, or shipped.")

        if self.storage.get_order(order_id) is not None:
            raise ValueError(f"Order '{order_id}' already exists.")

        order_data = {
            "order_id": order_id,
            "item_name": item_name,
            "quantity": quantity,
            "customer_id": customer_id,
            "status": status,
        }
        self.storage.save_order(order_id, order_data)
        return order_data

    def get_order_by_id(self, order_id: str):
        """Return an order, or None if its ID is not found.

        Raise ValueError if order_id is not a non-empty string.
        """
        if not isinstance(order_id, str) or not order_id.strip():
            raise ValueError("order_id must be a non-empty string.")

        return self.storage.get_order(order_id)

    def update_order_status(self, order_id: str, new_status: str):
        """Save and return the order with its updated status.

        Raise ValueError for an invalid ID or status, and OrderNotFoundError
        if a valid ID does not identify an existing order.
        """
        if not isinstance(new_status, str) or new_status not in (
            "pending", "processing", "shipped"
        ):
            raise ValueError(
                "new_status must be pending, processing, or shipped."
            )

        order_data = self.get_order_by_id(order_id)
        if order_data is None:
            raise OrderNotFoundError(f"Order '{order_id}' not found.")

        order_data["status"] = new_status
        self.storage.save_order(order_id, order_data)
        return order_data

    def list_all_orders(self):
        return list(self.storage.get_all_orders().values())

    def list_orders_by_status(self, status: str):
        if not isinstance(status, str) or status not in (
            "pending", "processing", "shipped"
        ):
            raise ValueError("status must be pending, processing, or shipped.")

        return [
            order
            for order in self.list_all_orders()
            if order["status"] == status
        ]
