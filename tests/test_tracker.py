from datetime import date

from expense_tracker import analytics, models
from expense_tracker.entities import Budget, Transaction, TransactionType
from expense_tracker.exceptions import (
    DataStorageError,
    InvalidAmountError,
    TransactionNotFoundError,
)
from expense_tracker.tracker import ExpenseTracker
from tests.base import TempDBTestCase


class EntitiesTests(TempDBTestCase):
    def test_transaction_formatted(self):
        t = Transaction(350, TransactionType.EXPENSE, "Food", date(2024, 3, 15))
        self.assertEqual(t.formatted(), "- 350.00 UAH [Food] 2024-03-15")
        t = Transaction(5000, TransactionType.INCOME, "Salary", date(2024, 3, 15))
        self.assertEqual(t.formatted(), "+ 5000.00 UAH [Salary] 2024-03-15")

    def test_budget_math(self):
        b = Budget("Food", 1000, 1500)
        self.assertTrue(b.is_exceeded())
        self.assertEqual(b.remaining(), -500)
        self.assertEqual(b.utilization_pct(), 150)
        self.assertEqual(Budget("X", 0).utilization_pct(), 0.0)


class TrackerTests(TempDBTestCase):
    def setUp(self):
        super().setUp()
        self.tracker = ExpenseTracker()

    def test_add_and_list(self):
        self.assertEqual(self.tracker.add_income(5000, "Salary"), 1)
        self.assertEqual(self.tracker.add_expense(350, "Food", "Обід"), 2)
        txs = self.tracker.get_all_transactions()
        self.assertEqual(len(txs), 2)
        self.assertIsInstance(txs[0], Transaction)
        self.assertEqual(txs[1].description, "Обід")

    def test_invalid_amount_returns_none_and_saves_nothing(self):
        for bad in (-100, 0, "abc", True):
            self.assertIsNone(self.tracker.add_expense(bad, "Food"))
        self.assertEqual(self.tracker.get_all_transactions(), [])

    def test_models_layer_rejects_bad_input(self):
        with self.assertRaises(InvalidAmountError):
            models.add_transaction(self.tracker.user_id, -1, "income", "X")
        with self.assertRaises(ValueError):
            models.add_transaction(self.tracker.user_id, 1, "gift", "X")

    def test_balance_and_report(self):
        self.tracker.add_income(5000, "Salary")
        self.tracker.add_expense(350, "Food")
        self.tracker.add_expense(1200, "Food")
        self.assertEqual(self.tracker.calculate_balance(), 3450.0)
        report = self.tracker.get_report()
        self.assertEqual(report["total_incomes"], 5000)
        self.assertEqual(report["total_expenses"], 1550)
        self.assertEqual(report["balance"], 3450)

    def test_empty_balance_is_zero(self):
        self.assertEqual(self.tracker.calculate_balance(), 0.0)

    def test_filters(self):
        self.tracker.add_income(5000, "Salary", date="2026-08-01")
        self.tracker.add_expense(100, "Food", date="2026-08-02")
        self.tracker.add_expense(200, "Transport", date="2026-09-02")
        f = self.tracker.get_filtered_transactions
        self.assertEqual(len(f(transaction_type="expense")), 2)
        self.assertEqual(len(f(category="food")), 1)
        self.assertEqual(len(f(month="2026-08")), 2)
        self.assertEqual(f(month="2020-01"), [])

    def test_delete(self):
        tx_id = self.tracker.add_expense(100, "Food")
        self.assertEqual(self.tracker.delete_transaction(tx_id), tx_id)
        self.assertEqual(self.tracker.get_all_transactions(), [])
        with self.assertRaises(TransactionNotFoundError):
            self.tracker.delete_transaction(999)

    def test_budget_set_update_and_status(self):
        first_id = self.tracker.set_budget("Food", 1000)
        self.assertEqual(self.tracker.set_budget("Food", 3000), first_id)
        self.assertEqual(len(self.tracker.get_budgets()), 1)
        self.assertEqual(self.tracker.get_budgets()[0].monthly_limit, 3000)

        self.tracker.add_expense(3500, "Food")
        self.tracker.add_expense(50, "Food", date="2020-01-01")  # інший місяць
        status = self.tracker.get_budget_status()[0]
        self.assertEqual(status.spent, 3500)
        self.assertTrue(status.is_exceeded())

        with self.assertRaises(InvalidAmountError):
            self.tracker.set_budget("Food", -1)

    def test_users_are_isolated(self):
        other = ExpenseTracker(username="other", email="other@example.com")
        self.tracker.add_expense(100, "Food")
        self.assertEqual(other.get_all_transactions(), [])
        self.assertEqual(other.calculate_balance(), 0.0)

    def test_same_user_is_reused(self):
        again = ExpenseTracker()
        self.assertEqual(again.user_id, self.tracker.user_id)

    def test_duplicate_user_raises(self):
        with self.assertRaises(DataStorageError):
            models.create_user("local_user", "another@example.com")

    def test_analytics_sorting_and_category(self):
        self.tracker.add_expense(100, "Food")
        self.tracker.add_expense(900, "Food")
        self.tracker.add_income(50, "Gift")
        amounts = [t.amount for t in self.tracker.get_sorted_by_amount()]
        self.assertEqual(amounts, [900, 100, 50])
        self.assertEqual(len(analytics.formatted_by_category(
            self.tracker.get_all_transactions(), "FOOD")), 2)
