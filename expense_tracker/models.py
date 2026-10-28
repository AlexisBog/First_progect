"""
Функції для роботи з користувачами, транзакціями та бюджетами у SQLite.

Повертають dataclass-об'єкти з entities.py (User/Transaction/Budget), а не
"сирі" dict-рядки з БД — tracker.py та cli.py працюють саме з ними.
Агрегати (get_balance, get_expenses_by_category) лишаються dict/float,
бо вони не відповідають жодному конкретному рядку таблиці.
"""

import sqlite3
from datetime import date, datetime

from .database import get_connection
from .entities import Budget, Transaction, TransactionType, User
from .exceptions import InvalidAmountError, DataStorageError
from .logger import logger


def _row_to_transaction(row: sqlite3.Row) -> Transaction:
    return Transaction(
        id=row["id"],
        amount=row["amount"],
        transaction_type=TransactionType(row["transaction_type"]),
        category=row["category"],
        date=date.fromisoformat(row["date"]),
        description=row["description"] or "",
    )


def create_user(username: str, email: str) -> int:
    """Створює користувача і повертає його id."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (username, email) VALUES (?, ?)",
            (username, email),
        )
        conn.commit()
        user_id = cursor.lastrowid
        logger.info(f"Створено користувача '{username}' (id={user_id}).")
        return user_id
    except sqlite3.IntegrityError as e:
        logger.warning(f"Не вдалося створити користувача '{username}': {e}")
        raise DataStorageError(f"Користувач з таким username/email вже існує: {e}")
    finally:
        conn.close()


def get_user(user_id: int) -> User | None:
    """Повертає User за id, або None, якщо такого немає."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, email FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        if row is None:
            return None
        return User(id=row["id"], username=row["username"], email=row["email"])
    finally:
        conn.close()


def add_transaction(
    user_id: int,
    amount: float,
    transaction_type: str,
    category: str,
    description: str = "",
    date: str = None,
) -> int:
    """Додає транзакцію (дохід або витрату) і повертає її id."""
    if amount <= 0:
        raise InvalidAmountError("Сума повинна бути більшою за 0!")

    try:
        TransactionType(transaction_type)  # валідація через Enum замість ручного if
    except ValueError:
        raise ValueError("transaction_type має бути 'income' або 'expense'")

    date = date or datetime.now().strftime("%Y-%m-%d")
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        raise ValueError(f"невірна дата '{date}', очікується YYYY-MM-DD")

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO transactions (amount, transaction_type, category, date, description, user_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (amount, transaction_type, category, date, description, user_id),
        )
        conn.commit()
        transaction_id = cursor.lastrowid
        logger.info(
            f"Додано транзакцію id={transaction_id} ({transaction_type}, "
            f"{amount:.2f}, {category}) для user_id={user_id}."
        )
        return transaction_id
    finally:
        conn.close()


def get_all_transactions(user_id: int) -> list[Transaction]:
    """Повертає всі транзакції користувача як список Transaction, за датою."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, amount, transaction_type, category, date, description
            FROM transactions
            WHERE user_id = ?
            ORDER BY date, id
            """,
            (user_id,),
        )
        return [_row_to_transaction(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_balance(user_id: int) -> float:
    """Повертає різницю між доходами та витратами користувача."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT
                SUM(CASE WHEN transaction_type = 'income' THEN amount ELSE 0 END) AS total_income,
                SUM(CASE WHEN transaction_type = 'expense' THEN amount ELSE 0 END) AS total_expense
            FROM transactions
            WHERE user_id = ?
            """,
            (user_id,),
        )
        row = cursor.fetchone()
        total_income = row["total_income"] or 0.0
        total_expense = row["total_expense"] or 0.0
        return round(total_income - total_expense, 2)
    finally:
        conn.close()


def get_expenses_by_category(user_id: int) -> list[dict]:
    """Повертає витрати користувача, згруповані за категорією (агрегат, не Transaction)."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT category, SUM(amount) AS total
            FROM transactions
            WHERE user_id = ? AND transaction_type = 'expense'
            GROUP BY category
            ORDER BY total DESC
            """,
            (user_id,),
        )
        return [{"category": r["category"], "total": r["total"]} for r in cursor.fetchall()]
    finally:
        conn.close()


def set_budget(user_id: int, category: str, monthly_limit: float) -> int:
    """Встановлює місячний бюджет для категорії і повертає id запису.

    Якщо бюджет для цієї категорії вже є — оновлює ліміт замість дубля.
    """
    if monthly_limit <= 0:
        raise InvalidAmountError("Ліміт бюджету повинен бути більшим за 0!")

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id FROM budgets WHERE user_id = ? AND category = ?",
            (user_id, category),
        )
        existing = cursor.fetchone()

        if existing:
            cursor.execute(
                "UPDATE budgets SET monthly_limit = ? WHERE id = ?",
                (monthly_limit, existing["id"]),
            )
            conn.commit()
            logger.warning(f"Бюджет для категорії '{category}' вже існує, оновлюємо ліміт.")
            return existing["id"]

        cursor.execute(
            "INSERT INTO budgets (category, monthly_limit, user_id) VALUES (?, ?, ?)",
            (category, monthly_limit, user_id),
        )
        conn.commit()
        budget_id = cursor.lastrowid
        logger.info(f"Встановлено бюджет для категорії '{category}': {monthly_limit:.2f}.")
        return budget_id
    finally:
        conn.close()


def get_budgets(user_id: int) -> list[Budget]:
    """Повертає всі бюджети користувача (без урахування фактичних витрат)."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, category, monthly_limit FROM budgets WHERE user_id = ?",
            (user_id,),
        )
        return [
            Budget(id=r["id"], category=r["category"], monthly_limit=r["monthly_limit"])
            for r in cursor.fetchall()
        ]
    finally:
        conn.close()


def delete_transaction(transaction_id: int) -> bool:
    """Видаляє транзакцію за id. Повертає True, якщо запис був видалений."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))
        conn.commit()
        deleted = cursor.rowcount > 0
        if deleted:
            logger.info(f"Видалено транзакцію id={transaction_id}.")
        else:
            logger.warning(f"Спроба видалення неіснуючої транзакції id={transaction_id}.")
        return deleted
    finally:
        conn.close()


def check_budget_status(user_id: int) -> list[Budget]:
    """
    Повертає бюджети користувача з підставленими фактичними витратами
    поточного місяця (Budget.spent) — Budget.is_exceeded()/utilization_pct()
    дають решту. Друк попереджень — відповідальність викликача (cli.py/seed.py),
    не цієї функції.
    """
    current_month = datetime.now().strftime("%Y-%m")

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT
                b.id AS id,
                b.category AS category,
                b.monthly_limit AS monthly_limit,
                COALESCE(SUM(t.amount), 0) AS spent
            FROM budgets b
            LEFT JOIN transactions t
                ON t.category = b.category
                AND t.user_id = b.user_id
                AND t.transaction_type = 'expense'
                AND strftime('%Y-%m', t.date) = ?
            WHERE b.user_id = ?
            GROUP BY b.id, b.category, b.monthly_limit
            """,
            (current_month, user_id),
        )
        rows = cursor.fetchall()
    finally:
        conn.close()

    budgets = [
        Budget(id=r["id"], category=r["category"], monthly_limit=r["monthly_limit"], spent=r["spent"] or 0.0)
        for r in rows
    ]

    for b in budgets:
        if b.is_exceeded():
            logger.warning(
                f"Перевищено бюджет для '{b.category}': витрачено {b.spent:.2f} з {b.monthly_limit:.2f}"
            )

    return budgets
