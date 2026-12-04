import sqlite3
from datetime import date

import pytest

from expense_tracker import models
from expense_tracker.entities import Budget, Transaction, TransactionType, User
from expense_tracker.exceptions import DataStorageError, InvalidAmountError


# ---------- Користувачі ----------

def test_create_user_returns_new_id(user_id):
    new_id = models.create_user("alex", "alex@example.com")
    assert new_id == user_id + 1


def test_create_user_duplicate_username_raises(user_id):
    with pytest.raises(DataStorageError):
        models.create_user("local_user", "another@example.com")


def test_create_user_duplicate_email_raises(user_id):
    with pytest.raises(DataStorageError):
        models.create_user("someone_else", "local_user@example.com")


def test_get_user_returns_user_object(user_id):
    user = models.get_user(user_id)
    assert isinstance(user, User)
    assert user.username == "local_user"
    assert user.email == "local_user@example.com"


def test_get_user_unknown_id_returns_none(tracker):
    assert models.get_user(999) is None


# ---------- add_transaction ----------

def test_add_transaction_returns_incrementing_ids(user_id):
    first = models.add_transaction(user_id, 10, "expense", "Food")
    second = models.add_transaction(user_id, 20, "income", "Gift")
    assert (first, second) == (1, 2)


@pytest.mark.parametrize("bad_amount", [0, -1, -0.01])
def test_add_transaction_non_positive_amount_raises(user_id, bad_amount):
    with pytest.raises(InvalidAmountError):
        models.add_transaction(user_id, bad_amount, "expense", "Food")


def test_add_transaction_smallest_positive_amount_is_accepted(user_id):
    assert models.add_transaction(user_id, 0.01, "expense", "Food") == 1


def test_add_transaction_unknown_type_raises(user_id):
    with pytest.raises(ValueError, match="income"):
        models.add_transaction(user_id, 10, "gift", "Food")


@pytest.mark.parametrize("bad_date", ["2024-13-45", "вчора", "2024/01/01", "2024-1-1x"])
def test_add_transaction_invalid_date_raises(user_id, bad_date):
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        models.add_transaction(user_id, 10, "expense", "Food", date=bad_date)


def test_add_transaction_without_date_uses_today(user_id):
    models.add_transaction(user_id, 10, "expense", "Food")
    assert models.get_all_transactions(user_id)[0].date == date.today()


def test_add_transaction_unknown_user_violates_foreign_key(tracker):
    with pytest.raises(sqlite3.IntegrityError):
        models.add_transaction(999, 10, "expense", "Food")


def test_add_transaction_saves_all_fields(user_id):
    models.add_transaction(user_id, 350, "expense", "Food", "Обід", "2026-08-02")
    saved = models.get_all_transactions(user_id)[0]
    assert saved == Transaction(
        350, TransactionType.EXPENSE, "Food", date(2026, 8, 2), "Обід", id=1
    )


# ---------- get_all_transactions ----------

def test_get_all_transactions_empty_returns_empty_list(user_id):
    assert models.get_all_transactions(user_id) == []


def test_get_all_transactions_ordered_by_date_then_id(user_id):
    models.add_transaction(user_id, 1, "expense", "A", date="2026-09-01")
    models.add_transaction(user_id, 2, "expense", "B", date="2026-08-01")
    models.add_transaction(user_id, 3, "expense", "C", date="2026-08-01")
    assert [t.category for t in models.get_all_transactions(user_id)] == ["B", "C", "A"]


def test_get_all_transactions_returns_only_own_records(user_id):
    other = models.create_user("other", "other@example.com")
    models.add_transaction(other, 10, "expense", "Food")
    assert models.get_all_transactions(user_id) == []


# ---------- get_balance ----------

def test_balance_of_new_user_is_zero(user_id):
    assert models.get_balance(user_id) == 0.0


def test_balance_is_income_minus_expenses(user_id):
    models.add_transaction(user_id, 5000, "income", "Salary")
    models.add_transaction(user_id, 350, "expense", "Food")
    assert models.get_balance(user_id) == 4650.0


def test_balance_can_be_negative(user_id):
    models.add_transaction(user_id, 100, "expense", "Food")
    assert models.get_balance(user_id) == -100.0


def test_balance_is_rounded_to_two_decimals(user_id):
    models.add_transaction(user_id, 0.1, "income", "A")
    models.add_transaction(user_id, 0.2, "income", "B")
    assert models.get_balance(user_id) == 0.3


# ---------- get_expenses_by_category ----------

def test_expenses_by_category_empty(user_id):
    assert models.get_expenses_by_category(user_id) == []


def test_expenses_by_category_groups_and_sorts_desc(user_id):
    models.add_transaction(user_id, 100, "expense", "Food")
    models.add_transaction(user_id, 900, "expense", "Food")
    models.add_transaction(user_id, 300, "expense", "Transport")
    models.add_transaction(user_id, 5000, "income", "Salary")
    assert models.get_expenses_by_category(user_id) == [
        {"category": "Food", "total": 1000},
        {"category": "Transport", "total": 300},
    ]


# ---------- Бюджети ----------

@pytest.mark.parametrize("bad_limit", [0, -1, -0.5])
def test_set_budget_non_positive_limit_raises(user_id, bad_limit):
    with pytest.raises(InvalidAmountError):
        models.set_budget(user_id, "Food", bad_limit)


def test_set_budget_creates_record(user_id):
    models.set_budget(user_id, "Food", 1000)
    assert models.get_budgets(user_id) == [Budget("Food", 1000, id=1)]


def test_set_budget_existing_category_updates_instead_of_duplicating(user_id):
    first_id = models.set_budget(user_id, "Food", 1000)
    second_id = models.set_budget(user_id, "Food", 3000)
    budgets = models.get_budgets(user_id)
    assert second_id == first_id
    assert len(budgets) == 1
    assert budgets[0].monthly_limit == 3000


def test_set_budget_different_categories_get_different_ids(user_id):
    assert models.set_budget(user_id, "Food", 1000) != models.set_budget(user_id, "Fun", 500)


def test_get_budgets_empty(user_id):
    assert models.get_budgets(user_id) == []


def test_budget_status_is_empty_without_budgets(user_id):
    assert models.check_budget_status(user_id) == []


def test_budget_status_without_spending_is_zero(user_id):
    models.set_budget(user_id, "Food", 1000)
    status = models.check_budget_status(user_id)[0]
    assert status.spent == 0
    assert not status.is_exceeded()


def test_budget_status_counts_only_current_month_expenses(user_id):
    models.set_budget(user_id, "Food", 1000)
    models.add_transaction(user_id, 300, "expense", "Food")
    models.add_transaction(user_id, 700, "expense", "Food", date="2020-01-01")
    models.add_transaction(user_id, 999, "income", "Food")
    assert models.check_budget_status(user_id)[0].spent == 300


def test_budget_status_exceeded(user_id):
    models.set_budget(user_id, "Food", 1000)
    models.add_transaction(user_id, 1200, "expense", "Food")
    assert models.check_budget_status(user_id)[0].is_exceeded()


def test_budget_status_ignores_other_users_expenses(user_id):
    other = models.create_user("other", "other@example.com")
    models.set_budget(user_id, "Food", 1000)
    models.add_transaction(other, 500, "expense", "Food")
    assert models.check_budget_status(user_id)[0].spent == 0


# ---------- delete_transaction ----------

def test_delete_existing_transaction_returns_true(user_id):
    tx_id = models.add_transaction(user_id, 10, "expense", "Food")
    assert models.delete_transaction(tx_id) is True
    assert models.get_all_transactions(user_id) == []


def test_delete_unknown_transaction_returns_false(tracker):
    assert models.delete_transaction(999) is False


def test_delete_removes_only_requested_transaction(user_id):
    keep = models.add_transaction(user_id, 10, "expense", "Food")
    drop = models.add_transaction(user_id, 20, "expense", "Food")
    models.delete_transaction(drop)
    assert [t.id for t in models.get_all_transactions(user_id)] == [keep]
