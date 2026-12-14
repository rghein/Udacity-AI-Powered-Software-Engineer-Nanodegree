import threading
import unittest
from concurrent.futures import ThreadPoolExecutor

from balance.balance import Balance
from transaction.transaction import Transaction
from transaction.transaction_category import TransactionCategory


class TestBalance(unittest.TestCase):

    def setUp(self):
        self.balance = Balance.get_instance()
        self.balance.reset()

    def test_initial_balance(self):
        self.assertEqual(self.balance.get_balance(), 0.0)

    def test_singleton_instance(self):
        balance1 = Balance.get_instance()
        balance2 = Balance.get_instance()
        self.assertIs(balance1, balance2)

    def test_singleton_instance_across_threads(self):
        original_instance = Balance._instance
        self.addCleanup(setattr, Balance, "_instance", original_instance)
        Balance._instance = None

        thread_count = 20
        barrier = threading.Barrier(thread_count)

        def get_balance_instance(_):
            barrier.wait(timeout=10)
            return Balance.get_instance()

        with ThreadPoolExecutor(max_workers=thread_count) as executor:
            instances = list(executor.map(
                get_balance_instance, range(thread_count)
            ))

        first_instance = instances[0]
        for instance in instances:
            self.assertIs(instance, first_instance)

        self.assertIs(Balance._instance, first_instance)
        self.assertEqual(first_instance.get_balance(), 0.0)

    def test_add_income(self):
        self.balance.add_income(100)
        self.assertEqual(self.balance.get_balance(), 100)

    def test_add_expense(self):
        self.balance.add_expense(40)
        self.assertEqual(self.balance.get_balance(), -40)

    def test_apply_transaction_income(self):
        t = Transaction(150, TransactionCategory.INCOME)
        self.balance.apply_transaction(t)
        self.assertEqual(self.balance.get_balance(), 150)

    def test_apply_transaction_expense(self):
        t = Transaction(60, TransactionCategory.EXPENSE)
        self.balance.apply_transaction(t)
        self.assertEqual(self.balance.get_balance(), -60)

    def test_apply_transaction_invalid_category(self):
        class FakeCategory:
            pass

        t = Transaction(100, FakeCategory())
        with self.assertRaises(ValueError):
            self.balance.apply_transaction(t)

    def test_reset(self):
        self.balance.add_income(100)
        self.balance.add_expense(50)
        self.balance.reset()
        self.assertEqual(self.balance.get_balance(), 0.0)

    def test_repeated_construction_preserves_shared_state(self):
        self.balance.add_income(100)
        observer = object()
        self.balance.register_observer(observer)
        self.addCleanup(self.balance._observers.remove, observer)

        direct = Balance()
        shared = Balance.get_instance()

        self.assertIs(direct, self.balance)
        self.assertIs(shared, self.balance)
        self.assertEqual(direct.get_balance(), 100)
        self.assertIn(observer, direct._observers)


if __name__ == "__main__":
    unittest.main()
