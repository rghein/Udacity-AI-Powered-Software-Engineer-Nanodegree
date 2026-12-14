# transaction_adapter.py

from transaction.transaction import Transaction
from transaction.transaction_category import TransactionCategory


class TransactionAdapter:
    def __init__(self, external_transaction):
        self.external_transaction = external_transaction

    def to_transaction(self):
        """Convert an external transaction to a standard Transaction."""
        external = self.external_transaction

        if not hasattr(external, "typ"):
            raise ValueError("External transaction missing 'typ' attribute")

        if external.typ == "income":
            category = TransactionCategory.INCOME
        elif external.typ == "expense":
            category = TransactionCategory.EXPENSE
        else:
            raise ValueError(f"Unknown transaction type: {external.typ}")

        return Transaction(external.amount, category)
