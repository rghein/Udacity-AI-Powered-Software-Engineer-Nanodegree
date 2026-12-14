class ApplyTransactionCommand:
    """Represent applying a transaction as an executable action."""

    def __init__(self, balance, transaction):
        self.balance = balance
        self.transaction = transaction

    def execute(self):
        """Apply the stored transaction to the shared balance."""
        self.balance.apply_transaction(self.transaction)
