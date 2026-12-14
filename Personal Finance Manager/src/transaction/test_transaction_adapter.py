import unittest
from transaction.external_income_transaction import ExternalFreelanceIncome
from transaction.transaction_adapter import TransactionAdapter
from transaction.transaction import Transaction
from transaction.transaction_category import TransactionCategory


class TestTransactionAdapter(unittest.TestCase):

    def test_adapter_converts_freelance_income(self):
        ext_txn = ExternalFreelanceIncome(
            500, "INV-12345", "Website development"
        )
        adapter = TransactionAdapter(ext_txn)
        txn = adapter.to_transaction()
        self.assertEqual(txn, Transaction(500, TransactionCategory.INCOME))

    def test_adapter_converts_expense(self):
        external = ExternalFreelanceIncome(75, "INV-123", "Test")
        external.typ = "expense"

        transaction = TransactionAdapter(external).to_transaction()

        self.assertEqual(
            transaction,
            Transaction(75, TransactionCategory.EXPENSE),
        )

    def test_adapter_rejects_unknown_type(self):
        external = ExternalFreelanceIncome(75, "INV-123", "Test")
        external.typ = "transfer"

        with self.assertRaises(ValueError):
            TransactionAdapter(external).to_transaction()

    def test_adapter_rejects_missing_type(self):
        external = ExternalFreelanceIncome(75, "INV-123", "Test")
        del external.typ

        with self.assertRaises(ValueError):
            TransactionAdapter(external).to_transaction()


if __name__ == "__main__":
    unittest.main()
