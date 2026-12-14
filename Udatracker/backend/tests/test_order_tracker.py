import pytest
from unittest.mock import Mock
from ..order_tracker import OrderTracker

# --- Fixtures for Unit Tests ---


@pytest.fixture
def mock_storage():
    """
    Provides a mock storage object for tests.
    This mock will be configured to simulate various storage behaviors.
    """
    mock = Mock()
    # By default, mock get_order to return None (no order found)
    mock.get_order.return_value = None
    # By default, mock get_all_orders to return an empty dict
    mock.get_all_orders.return_value = {}
    return mock


@pytest.fixture
def order_tracker(mock_storage):
    """
    Provides an OrderTracker instance initialized with the mock_storage.
    """
    return OrderTracker(mock_storage)


def test_add_order_saves_details_with_pending_status(
    order_tracker, mock_storage
):
    expected_order = {
        "order_id": "ORD001",
        "item_name": "Laptop",
        "quantity": 2,
        "customer_id": "CUST001",
        "status": "pending",
    }

    order_tracker.add_order("ORD001", "Laptop", 2, "CUST001")

    mock_storage.save_order.assert_called_once_with("ORD001", expected_order)


def test_add_order_rejects_duplicate_id(order_tracker, mock_storage):
    existing_order = {
        "order_id": "ORD001",
        "item_name": "Laptop",
        "quantity": 2,
        "customer_id": "CUST001",
        "status": "pending",
    }
    mock_storage.get_order.return_value = existing_order

    with pytest.raises(ValueError, match="already exists"):
        order_tracker.add_order("ORD001", "Phone", 1, "CUST002")

    mock_storage.save_order.assert_not_called()


@pytest.mark.parametrize("quantity", [0, -1, 1.5, "2", None, True, False])
def test_add_order_rejects_invalid_quantity(
    order_tracker, mock_storage, quantity
):
    with pytest.raises(ValueError, match="positive integer"):
        order_tracker.add_order("ORD001", "Laptop", quantity, "CUST001")

    mock_storage.save_order.assert_not_called()


@pytest.mark.parametrize("field", ["order_id", "item_name", "customer_id"])
@pytest.mark.parametrize("invalid_value", ["", "   ", "\t\n", None, 123, True])
def test_add_order_rejects_invalid_text_fields(
    order_tracker, mock_storage, field, invalid_value
):
    order_data = {
        "order_id": "ORD001",
        "item_name": "Laptop",
        "quantity": 2,
        "customer_id": "CUST001",
    }
    order_data[field] = invalid_value

    with pytest.raises(ValueError, match=field):
        order_tracker.add_order(**order_data)

    mock_storage.save_order.assert_not_called()


@pytest.mark.parametrize("status", ["pending", "processing", "shipped"])
def test_add_order_accepts_valid_status(order_tracker, mock_storage, status):
    expected_order = {
        "order_id": "ORD001",
        "item_name": "Laptop",
        "quantity": 2,
        "customer_id": "CUST001",
        "status": status,
    }

    result = order_tracker.add_order(
        "ORD001", "Laptop", 2, "CUST001", status=status
    )

    assert result == expected_order
    mock_storage.save_order.assert_called_once_with("ORD001", expected_order)


@pytest.mark.parametrize(
    "status", ["delivered", "", "   ", "Pending", None, 123, True, []]
)
def test_add_order_rejects_invalid_status(order_tracker, mock_storage, status):
    with pytest.raises(ValueError, match="status"):
        order_tracker.add_order(
            "ORD001", "Laptop", 2, "CUST001", status=status
        )

    mock_storage.save_order.assert_not_called()


def test_get_order_by_id_returns_existing_order(order_tracker, mock_storage):
    existing_order = {
        "order_id": "ORD001",
        "item_name": "Laptop",
        "quantity": 2,
        "customer_id": "CUST001",
        "status": "pending",
    }
    mock_storage.get_order.return_value = existing_order

    result = order_tracker.get_order_by_id("ORD001")

    assert result == existing_order
    mock_storage.get_order.assert_called_once_with("ORD001")


def test_get_order_by_id_returns_none_for_missing_order(
    order_tracker, mock_storage
):
    result = order_tracker.get_order_by_id("MISSING")

    assert result is None
    mock_storage.get_order.assert_called_once_with("MISSING")


@pytest.mark.parametrize("order_id", ["", "   ", "\t\n", None, 123, True])
def test_get_order_by_id_rejects_invalid_id(
    order_tracker, mock_storage, order_id
):
    with pytest.raises(ValueError, match="order_id"):
        order_tracker.get_order_by_id(order_id)

    mock_storage.get_order.assert_not_called()


def test_update_order_status_saves_updated_order(order_tracker, mock_storage):
    existing_order = {
        "order_id": "ORD001",
        "item_name": "Laptop",
        "quantity": 2,
        "customer_id": "CUST001",
        "status": "pending",
    }
    mock_storage.get_order.return_value = existing_order
    expected_order = {**existing_order, "status": "shipped"}

    result = order_tracker.update_order_status("ORD001", "shipped")

    assert result == expected_order
    mock_storage.get_order.assert_called_once_with("ORD001")
    mock_storage.save_order.assert_called_once_with("ORD001", expected_order)


def test_update_order_status_rejects_missing_order(
    order_tracker, mock_storage
):
    with pytest.raises(ValueError, match="not found"):
        order_tracker.update_order_status("MISSING", "shipped")

    mock_storage.get_order.assert_called_once_with("MISSING")
    mock_storage.save_order.assert_not_called()


@pytest.mark.parametrize(
    "new_status", ["delivered", "", "   ", "Pending", None, 123, True, []]
)
def test_update_order_status_rejects_invalid_status(
    order_tracker, mock_storage, new_status
):
    existing_order = {
        "order_id": "ORD001",
        "item_name": "Laptop",
        "quantity": 2,
        "customer_id": "CUST001",
        "status": "pending",
    }
    mock_storage.get_order.return_value = existing_order

    with pytest.raises(ValueError, match="status"):
        order_tracker.update_order_status("ORD001", new_status)

    mock_storage.save_order.assert_not_called()
    assert existing_order["status"] == "pending"


@pytest.mark.parametrize("order_id", ["", "   ", "\t\n", None, 123, True])
def test_update_order_status_rejects_invalid_id(
    order_tracker, mock_storage, order_id
):
    with pytest.raises(ValueError, match="order_id"):
        order_tracker.update_order_status(order_id, "shipped")

    mock_storage.get_order.assert_not_called()
    mock_storage.save_order.assert_not_called()


def test_list_all_orders_returns_stored_orders(order_tracker, mock_storage):
    first_order = {
        "order_id": "ORD001",
        "item_name": "Laptop",
        "quantity": 2,
        "customer_id": "CUST001",
        "status": "pending",
    }
    second_order = {
        "order_id": "ORD002",
        "item_name": "Phone",
        "quantity": 1,
        "customer_id": "CUST002",
        "status": "shipped",
    }
    mock_storage.get_all_orders.return_value = {
        "ORD001": first_order,
        "ORD002": second_order,
    }

    result = order_tracker.list_all_orders()

    assert isinstance(result, list)
    assert len(result) == 2
    assert {order["order_id"]: order for order in result} == {
        "ORD001": first_order,
        "ORD002": second_order,
    }
    mock_storage.get_all_orders.assert_called_once_with()


def test_list_all_orders_returns_empty_list(order_tracker, mock_storage):
    result = order_tracker.list_all_orders()

    assert result == []
    mock_storage.get_all_orders.assert_called_once_with()


@pytest.mark.parametrize("status", ["pending", "processing", "shipped"])
def test_list_orders_by_status_returns_only_matches(
    order_tracker, mock_storage, status
):
    orders = {
        "ORD001": {
            "order_id": "ORD001",
            "item_name": "Laptop",
            "quantity": 2,
            "customer_id": "CUST001",
            "status": "pending",
        },
        "ORD002": {
            "order_id": "ORD002",
            "item_name": "Phone",
            "quantity": 1,
            "customer_id": "CUST002",
            "status": "processing",
        },
        "ORD003": {
            "order_id": "ORD003",
            "item_name": "Mouse",
            "quantity": 3,
            "customer_id": "CUST003",
            "status": "shipped",
        },
        "ORD004": {
            "order_id": "ORD004",
            "item_name": "Keyboard",
            "quantity": 1,
            "customer_id": "CUST004",
            "status": "shipped",
        },
    }
    mock_storage.get_all_orders.return_value = orders
    expected_ids = {
        "pending": {"ORD001"},
        "processing": {"ORD002"},
        "shipped": {"ORD003", "ORD004"},
    }

    result = order_tracker.list_orders_by_status(status)

    assert isinstance(result, list)
    assert len(result) == len(expected_ids[status])
    assert {order["order_id"]: order for order in result} == {
        order_id: orders[order_id] for order_id in expected_ids[status]
    }
    mock_storage.get_all_orders.assert_called_once_with()


def test_list_orders_by_status_returns_empty_list_without_matches(
    order_tracker, mock_storage
):
    mock_storage.get_all_orders.return_value = {
        "ORD001": {
            "order_id": "ORD001",
            "item_name": "Laptop",
            "quantity": 2,
            "customer_id": "CUST001",
            "status": "pending",
        }
    }

    assert order_tracker.list_orders_by_status("shipped") == []
    mock_storage.get_all_orders.assert_called_once_with()


def test_list_orders_by_status_returns_empty_list_for_empty_storage(
    order_tracker, mock_storage
):
    assert order_tracker.list_orders_by_status("pending") == []
    mock_storage.get_all_orders.assert_called_once_with()


@pytest.mark.parametrize(
    "status", ["delivered", "", "   ", "Pending", None, 123, True, []]
)
def test_list_orders_by_status_rejects_invalid_status(
    order_tracker, mock_storage, status
):
    with pytest.raises(ValueError, match="status"):
        order_tracker.list_orders_by_status(status)

    mock_storage.get_all_orders.assert_not_called()
