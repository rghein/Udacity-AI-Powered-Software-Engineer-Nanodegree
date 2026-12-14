# balance.py

import threading

from transaction.transaction_category import TransactionCategory


class Balance:
    """Singleton to track the balance."""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        """Create the shared instance only once."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        # Initialize the balance and observers only once.
        with self._lock:
            if getattr(self, "_initialized", False):
                return

            self._balance = 0.0
            self._observers = []
            self._initialized = True

    @classmethod
    def get_instance(cls):
        """Return the shared balance instance."""
        return cls()

    def reset(self):
        """Reset the net balance to zero."""
        self._balance = 0.0

    def add_income(self, amount):
        """Add income to the balance."""
        self._balance += amount

    def add_expense(self, amount):
        """Subtract expense from the balance."""
        self._balance -= amount

    def apply_transaction(self, transaction):
        """
        Apply a Transaction object to update the balance.

        Args:
            transaction (Transaction): The transaction to apply.
        """
        if transaction.category == TransactionCategory.INCOME:
            self.add_income(transaction.amount)
        elif transaction.category == TransactionCategory.EXPENSE:
            self.add_expense(transaction.amount)
        else:
            raise ValueError("Unknown transaction category")

        # Notify after updating so observers get the latest balance
        self.notify_observers(transaction)

    def get_balance(self):
        """Get the current net balance."""
        return self._balance

    def summary(self):
        """Return a summary string of the net balance."""
        return f"Current Balance: ${self._balance:.2f}"

    def register_observer(self, observer):
        """Register an observer to receive balance updates."""
        if observer not in self._observers:
            self._observers.append(observer)

    def notify_observers(self, transaction):
        """Notify registered observers of the updated balance."""
        for observer in self._observers:
            observer.update(self._balance, transaction)
