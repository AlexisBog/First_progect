"""
Функціональна обробка списку Transaction (filter/map/reduce/sorted).

На відміну від models.get_balance() / get_expenses_by_category() (які
рахують суми одним SQL-запитом через SUM/GROUP BY), тут аналітика
робиться в Python над уже завантаженим списком об'єктів Transaction.
"""

from functools import reduce

from .entities import Transaction


def get_expenses(transactions: list[Transaction]) -> list[Transaction]:
    """Лише витрати."""
    return list(filter(lambda t: t.is_expense(), transactions))


def get_incomes(transactions: list[Transaction]) -> list[Transaction]:
    """Лише доходи."""
    return list(filter(lambda t: not t.is_expense(), transactions))


def total_amount(transactions: list[Transaction]) -> float:
    """Сума amount по списку транзакцій (доходів або витрат окремо)."""
    return reduce(lambda acc, t: acc + t.amount, transactions, 0.0)


def formatted_by_category(transactions: list[Transaction], category: str) -> list[str]:
    """Список formatted() для транзакцій заданої категорії (регістронезалежно)."""
    return list(map(
        lambda t: t.formatted(),
        filter(lambda t: t.category.lower() == category.lower(), transactions)
    ))


def sorted_by_amount_desc(transactions: list[Transaction]) -> list[Transaction]:
    """Транзакції від найбільшої суми до найменшої."""
    return sorted(transactions, key=lambda t: t.amount, reverse=True)


def build_report(transactions: list[Transaction]) -> dict:
    """Доходи / витрати / баланс одним викликом — для друку звіту в CLI."""
    incomes = get_incomes(transactions)
    expenses = get_expenses(transactions)
    total_incomes = total_amount(incomes)
    total_expenses = total_amount(expenses)
    return {
        "total_incomes": total_incomes,
        "total_expenses": total_expenses,
        "balance": total_incomes - total_expenses,
    }
