from datetime import date

import pytest

from expense_tracker.entities import Budget, Transaction, TransactionType, User


# ---------- Transaction ----------

def test_transaction_creation_sets_fields(expense):
    assert expense.amount == 350
    assert expense.transaction_type is TransactionType.EXPENSE
    assert expense.category == "Food"
    assert expense.date == date(2024, 3, 15)
    assert expense.description == "Обід"


def test_transaction_defaults():
    t = Transaction(10, TransactionType.INCOME, "Gift")
    assert t.date == date.today()
    assert t.description == ""
    assert t.id is None


def test_is_expense_true_only_for_expense(expense, income):
    assert expense.is_expense() is True
    assert income.is_expense() is False


def test_expense_formatted_has_minus_sign(expense):
    assert expense.formatted() == "- 350.00 UAH [Food] 2024-03-15"


def test_income_formatted_has_plus_sign(income):
    assert income.formatted() == "+ 5000.00 UAH [Salary] 2024-03-15"


def test_formatted_rounds_amount_to_two_decimals():
    t = Transaction(10.456, TransactionType.EXPENSE, "Food", date(2024, 1, 1))
    assert t.formatted() == "- 10.46 UAH [Food] 2024-01-01"


def test_transaction_to_dict(expense):
    assert expense.to_dict() == {
        "id": 1,
        "amount": 350,
        "transaction_type": "expense",
        "category": "Food",
        "date": "2024-03-15",
        "description": "Обід",
    }


def test_transaction_dict_roundtrip(expense):
    assert Transaction.from_dict(expense.to_dict()) == expense


def test_from_dict_without_date_uses_today():
    t = Transaction.from_dict({"amount": 5, "transaction_type": "income", "category": "Gift"})
    assert t.date == date.today()


def test_from_dict_none_description_becomes_empty_string():
    t = Transaction.from_dict(
        {"amount": 5, "transaction_type": "income", "category": "Gift", "description": None}
    )
    assert t.description == ""


@pytest.mark.parametrize("bad_type", ["gift", "", "INCOME"])
def test_from_dict_unknown_type_raises_value_error(bad_type):
    with pytest.raises(ValueError):
        Transaction.from_dict({"amount": 5, "transaction_type": bad_type, "category": "X"})


def test_from_dict_missing_amount_raises_key_error():
    with pytest.raises(KeyError):
        Transaction.from_dict({"transaction_type": "income", "category": "X"})


def test_from_dict_non_numeric_amount_raises_value_error():
    with pytest.raises(ValueError):
        Transaction.from_dict({"amount": "abc", "transaction_type": "income", "category": "X"})


def test_from_dict_invalid_date_raises_value_error():
    with pytest.raises(ValueError):
        Transaction.from_dict(
            {"amount": 1, "transaction_type": "income", "category": "X", "date": "2024-13-45"}
        )


# ---------- Budget ----------

@pytest.mark.parametrize(
    "limit, spent, remaining, exceeded, pct",
    [
        (1000, 0, 1000, False, 0.0),
        (1000, 500, 500, False, 50.0),
        (1000, 1000, 0, False, 100.0),  # рівно ліміт — ще не перевищено
        (1000, 1500, -500, True, 150.0),
    ],
)
def test_budget_math(limit, spent, remaining, exceeded, pct):
    b = Budget("Food", limit, spent)
    assert b.remaining() == remaining
    assert b.is_exceeded() is exceeded
    assert b.utilization_pct() == pct


def test_budget_zero_limit_utilization_does_not_divide_by_zero():
    assert Budget("Food", 0, 100).utilization_pct() == 0.0


def test_budget_default_spent_is_zero():
    assert Budget("Food", 1000).spent == 0.0


def test_budget_dict_roundtrip():
    b = Budget("Food", 1000, 250, id=7)
    assert Budget.from_dict(b.to_dict()) == b


def test_budget_from_dict_defaults_spent_to_zero():
    b = Budget.from_dict({"category": "Food", "monthly_limit": "1000"})
    assert b.monthly_limit == 1000.0
    assert b.spent == 0.0


# ---------- User ----------

def test_user_display_contains_name_email_and_currency():
    assert User("alex", "alex@example.com").display() == "alex <alex@example.com> (UAH)"


def test_user_custom_currency():
    assert "USD" in User("alex", "alex@example.com", currency="USD").display()


def test_transaction_type_values():
    assert TransactionType("income") is TransactionType.INCOME
    assert TransactionType.EXPENSE.value == "expense"
