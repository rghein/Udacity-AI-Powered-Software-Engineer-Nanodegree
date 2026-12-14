# Udatracker

A small order management app built with Flask and a browser frontend.
Users can create orders, retrieve order details, update statuses, and
filter orders by status.

## Requirements

- Python 3.10 or newer
- pip
- A web browser

## Setup

Run these commands from the `starter` directory.

Create a virtual environment:

```bash
python3 -m venv venv
```

Activate it on Linux or macOS:

```bash
source venv/bin/activate
```

On Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Install the dependencies:

```bash
python -m pip install -r backend/requirements.txt
```

If the virtual environment already exists, skip its creation and
activate it before installing dependencies.

## Run the App

From the `starter` directory, with the virtual environment active:

```bash
python -m backend.app
```

Open http://localhost:5000 in your browser.

Press `Ctrl+C` in the terminal to stop the server.

The app uses in-memory storage. All orders are lost when the server
restarts.

## Use the App

1. Create an order with a unique ID, item name, positive integer quantity,
   and customer ID. New orders default to `pending`.
2. Enter an order ID to retrieve its details.
3. Update an order to `pending`, `processing`, or `shipped`.
4. Refresh the order list or filter it by status.

## Run the Tests

From the `starter` directory, with the virtual environment active:

```bash
python -m pytest -q
```

The suite includes unit tests for order logic and integration tests for
the API endpoints.

## Project Structure

- `backend/app.py`: Flask routes and frontend serving
- `backend/order_tracker.py`: order logic and validation
- `backend/in_memory_storage.py`: temporary order storage
- `backend/tests/`: unit and integration tests
- `frontend/`: HTML, CSS, and JavaScript
- `pytest.ini`: test configuration

## Reflection

- Order validation was kept in `OrderTracker` and HTTP response handling in
  the Flask routes. This lets the business logic be tested independently
  of the API. A dedicated `OrderNotFoundError` distinguished missing
  orders from invalid input so the API can return appropriate responses.

- Writing tests before implementation helped define expected behavior.
  Tests highlighted that Python treats booleans as integers, so quantity
  validation explicitly rejects them.

- A further improvement would replace in-memory storage with persistent 
  storage so orders survive server restarts. Browser testing also showed 
  that error messages at the top of the page are easy to miss; displaying 
  them beside each form would make feedback clearer.
