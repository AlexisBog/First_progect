"""
ExpenseTracker — тонка обгортка над функціональним шаром models.py.
Раніше зберігав стан у пам'яті й писав його в JSON (storage.py);
тепер кожна операція одразу читає/пише в SQLite через models.py.
"""

from . import analytics, models
from .database import get_connection, init_db
from .decorators import log_transaction, validate_amount
from .entities import User
from .exceptions import TransactionNotFoundError
from .logger import logger


class ExpenseTracker:
    def __init__(self, username: str = "local_user", email: str = "local_user@example.com"):
        init_db()
        self.username = username
        self.user_id = self._get_or_create_user(username, email)
        logger.info(f"Трекер ініціалізовано для користувача '{username}' (id={self.user_id}).")

    @staticmethod
    def _get_or_create_user(username: str, email: str) -> int:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
        row = cursor.fetchone()
        conn.close()

        if row:
            return row["id"]
        return models.create_user(username, email)

    def get_user(self) -> User:
        return models.get_user(self.user_id)

    def add_transaction(
        self, amount: float, transaction_type: str, category: str, description: str = "", date: str = None
    ) -> int:
        return models.add_transaction(self.user_id, amount, transaction_type, category, description, date)

    @validate_amount
    @log_transaction
    def add_income(self, amount: float, category: str, description: str = "", date: str = None):
        """Додає дохід. При некоректній сумі декоратор validate_amount поверне None."""
        return self.add_transaction(amount, "income", category, description, date)

    @validate_amount
    @log_transaction
    def add_expense(self, amount: float, category: str, description: str = "", date: str = None):
        """Додає витрату. При некоректній сумі декоратор validate_amount поверне None."""
        return self.add_transaction(amount, "expense", category, description, date)

    @log_transaction
    def delete_transaction(self, transaction_id: int) -> int:
        deleted = models.delete_transaction(transaction_id)
        if not deleted:
            err_msg = f"Транзакцію з id={transaction_id} не знайдено."
            logger.warning(err_msg)
            raise TransactionNotFoundError(err_msg)
        return transaction_id

    def get_all_transactions(self) -> list:
        return models.get_all_transactions(self.user_id)

    def get_filtered_transactions(self, transaction_type: str = None, category: str = None, month: str = None) -> list:
        transactions = self.get_all_transactions()
        if transaction_type:
            transactions = [t for t in transactions if t.transaction_type.value == transaction_type]
        if category:
            transactions = [t for t in transactions if t.category.lower() == category.lower()]
        if month:
            transactions = [t for t in transactions if t.date.strftime("%Y-%m") == month]
        return transactions

    def get_expenses(self) -> list:
        return analytics.get_expenses(self.get_all_transactions())

    def get_incomes(self) -> list:
        return analytics.get_incomes(self.get_all_transactions())

    def get_report(self) -> dict:
        """Доходи/витрати/баланс через filter+reduce над списком Transaction."""
        return analytics.build_report(self.get_all_transactions())

    def get_category_formatted(self, category: str) -> list:
        return analytics.formatted_by_category(self.get_all_transactions(), category)

    def get_sorted_by_amount(self) -> list:
        return analytics.sorted_by_amount_desc(self.get_all_transactions())

    def calculate_balance(self) -> float:
        return models.get_balance(self.user_id)

    def get_expenses_by_category(self) -> list:
        return models.get_expenses_by_category(self.user_id)

    def set_budget(self, category: str, limit: float):
        return models.set_budget(self.user_id, category, limit)

    def get_budgets(self) -> list:
        return models.get_budgets(self.user_id)

    def get_budget_status(self) -> list:
        return models.check_budget_status(self.user_id)
