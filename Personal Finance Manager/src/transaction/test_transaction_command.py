import unittest
from unittest.mock import Mock

from balance.balance import Balance
from balance.balance_observer import IBalanceObserver
from transaction.transaction import Transaction
from transaction.transaction_category import TransactionCategory
from transaction.transaction_command import ApplyTransactionCommand


class TestApplyTransactionCommand(unittest.TestCase):
    def setUp(self):
        self.balance = Balance.get_instance()
        self.balance.reset()

        self.observer = Mock(spec=IBalanceObserver)
        self.balance.register_observer(self.observer)

        # Remove this test's observer even if an assertion fails.
        self.addCleanup(self.balance._observers.remove, self.observer)

    def test_execute_income(self):
        transaction = Transaction(100, TransactionCategory.INCOME)
        command = ApplyTransactionCommand(self.balance, transaction)

        # Creating the command should not apply it.
        self.assertEqual(self.balance.get_balance(), 0)
        self.observer.update.assert_not_called()

        command.execute()

        self.assertEqual(self.balance.get_balance(), 100)
        self.observer.update.assert_called_once_with(100, transaction)

    def test_execute_expense(self):
        transaction = Transaction(40, TransactionCategory.EXPENSE)
        command = ApplyTransactionCommand(self.balance, transaction)

        command.execute()

        self.assertEqual(self.balance.get_balance(), -40)
        self.observer.update.assert_called_once_with(-40, transaction)


if __name__ == "__main__":
    unittest.main()
