# Personal Finance Manager

A Python application that demonstrates four object-oriented design
patterns through a simple personal finance manager.

The application processes income and expenses, tracks a shared balance,
converts external freelance income into standard transactions, and
notifies observers when the balance changes.

## Features

- Track income, expenses, and the current balance.
- Convert external freelance income into internal transactions.
- Print transaction details and updated balances.
- Display alerts when the balance falls below a configured threshold.
- Execute transactions through command objects.

## Requirements

- Python 3.10 or newer.
- No third-party packages are required.

## Run the Application

Open a terminal in the project directory and navigate to the src folder:

```bash
cd src
```

Run the demonstration:

```bash
python main.py
```

The demonstration processes four standard transactions and one external
freelance income transaction. It prints balance updates and any
low-balance alerts, ending with a balance of $1,375.00.

## Customize the Demonstration

In `src/main.py`:

- Edit the `transactions` list to change the income and expense examples.
- Edit the `ExternalFreelanceIncome` arguments to change the freelance
  payment amount, invoice ID, and project description.
- Change the `LowBalanceAlertObserver` threshold to configure when
  low-balance alerts appear.

Transaction amounts represent positive values; the `INCOME` or `EXPENSE`
category determines whether the amount is added or subtracted.

## Run the Tests

From the `src` directory, run:

```bash
python -m unittest
```

The tests cover balance management, transactions, external transaction
conversion, observer behavior, and transaction commands. A multithreaded
test checks that concurrent first-time calls return the same `Balance`
instance.


## Design Patterns and Reflection

### Singleton — Balance Management

The `Balance` class uses the Singleton pattern to maintain one shared
balance manager. Its `__new__()` method uses a class-level `threading.Lock`
with double-checked locking to create the instance once, even when multiple
threads request it concurrently, and returns it on subsequent calls.
Both `Balance()` and
`Balance.get_instance()` return that same object.

The same lock protects an initialization guard and the initial state
assignments, preventing repeated or concurrent constructor calls from
resetting the balance or removing registered observers. This locking
protects instance creation and initialization; balance updates themselves
are not synchronized.

This pattern was chosen because the application manages a single balance.
Sharing one instance ensures that transactions and commands update
the same total.

A trade-off is that shared state persists between tests. Tests must
reset the balance and clean up observer registrations to avoid
affecting one another.

### Adapter — External Transactions

The `TransactionAdapter` converts an external transaction into the
internal `Transaction` format. It reads the external object's `amount`
and `typ` attributes, maps "income" or "expense" to the corresponding
`TransactionCategory`, and returns a standard transaction.

This pattern was chosen so the balance manager can process external
transactions without knowing their original format. This keeps
conversion logic separate from balance management and makes it
easier to integrate other data sources.

The adapter also rejects missing or unknown transaction types,
preventing unsupported data from reaching the balance manager.

A trade-off is that the adapter depends on the external object's
attribute names and type values. If that interface changes, the
adapter must change too. Sources with different formats may need
their own adapters.

### Observer — Balance Updates and Alerts

The `Balance` class uses the Observer pattern to notify registered
observers after a transaction updates the balance. Each observer
receives the updated balance and the transaction that caused the change.

`PrintObserver` displays the transaction and updated balance.
`LowBalanceAlertObserver` prints an alert when the balance is below
its configured threshold and clears its alert state when the balance
recovers.

This pattern was chosen to separate balance calculations from the actions
triggered by balance changes. Additional observers, such as a transaction
logger, could be registered without changing the calculation logic.

A trade-off is that observer registrations require cleanup, particularly
in tests because the Singleton retains them.

### Command — Applying Transactions

The `ApplyTransactionCommand` class uses the Command pattern to
represent applying a transaction as an object. It stores a balance
manager and a transaction. Calling `execute()` delegates the balance
update to `Balance.apply_transaction()`.

This pattern was chosen to separate creating an action from executing
it. The main application creates commands for its transactions and
then executes them. This structure could support queued actions or
a command history.

The command is straightforward to test: creating it should leave the
balance unchanged, while executing it should update the balance and
notify observers.

A trade-off is that the pattern adds another class and method call to an operation that could otherwise be performed directly.
