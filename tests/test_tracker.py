import pytest

from expense_tracker.entities import Transaction, User
from expense_tracker.exceptions import InvalidAmountError, TransactionNotFoundError
from expense_tracker.tracker import ExpenseTracker


# ---------- Створення ----------

def test_tracker_creates_default_user(tracker):
    user = tracker.get_user()
    assert isinstance(user, User)
    assert user.username == "local_user"


def test_same_user_is_reused_between_instances(tracker):
    assert ExpenseTracker().user_id == tracker.user_id


def test_tracker_with_custom_username_gets_own_user_id(tracker):
    other = ExpenseTracker(username="other", email="other@example.com")
    assert other.user_id != tracker.user_id
    assert other.get_user().email == "other@example.com"


def test_users_data_is_isolated(tracker):
    other = ExpenseTracker(username="other", email="other@example.com")
    tracker.add_expense(100, "Food")
    assert other.get_all_transactions() == []
    assert other.calculate_balance() == 0.0


# ---------- Додавання ----------

def test_add_income_and_expense_return_ids(tracker):
    assert tracker.add_income(5000, "Salary") == 1
    assert tracker.add_expense(350, "Food", "Обід") == 2


def test_added_transactions_are_transaction_objects(tracker):
    tracker.add_expense(350, "Food", "Обід")
    saved = tracker.get_all_transactions()[0]
    assert isinstance(saved, Transaction)
    assert saved.amount == 350
    assert saved.category == "Food"
    assert saved.description == "Обід"
    assert saved.is_expense()


def test_add_income_is_saved_as_income(tracker):
    tracker.add_income(5000, "Salary")
    assert not tracker.get_all_transactions()[0].is_expense()


@pytest.mark.parametrize("bad_amount", [-100, 0, 0.0, "abc", None, True, False])
def test_add_expense_invalid_amount_returns_none(tracker, bad_amount):
    assert tracker.add_expense(bad_amount, "Food") is None


@pytest.mark.parametrize("bad_amount", [-100, 0, "abc", True])
def test_add_income_invalid_amount_returns_none(tracker, bad_amount):
    assert tracker.add_income(bad_amount, "Salary") is None


def test_invalid_amount_saves_nothing(tracker):
    tracker.add_expense(-100, "Food")
    tracker.add_income(0, "Salary")
    assert tracker.get_all_transactions() == []


def test_add_transaction_without_decorator_raises_on_bad_amount(tracker):
    with pytest.raises(InvalidAmountError):
        tracker.add_transaction(-1, "expense", "Food")


def test_add_expense_invalid_date_raises(tracker):
    with pytest.raises(ValueError):
        tracker.add_expense(10, "Food", date="31-12-2026")


def test_add_expense_with_empty_category_is_stored(tracker):
    tracker.add_expense(10, "")
    assert tracker.get_all_transactions()[0].category == ""


# ---------- Баланс і звіти ----------

def test_balance_of_empty_tracker_is_zero(tracker):
    assert tracker.calculate_balance() == 0.0


def test_balance_of_filled_tracker(filled_tracker):
    assert filled_tracker.calculate_balance() == 3250.0


def test_report_of_filled_tracker(filled_tracker):
    assert filled_tracker.get_report() == {
        "total_incomes": 5000,
        "total_expenses": 1750,
        "balance": 3250,
    }


def test_expenses_and_incomes_split(filled_tracker):
    assert len(filled_tracker.get_expenses()) == 3
    assert len(filled_tracker.get_incomes()) == 1


def test_expenses_by_category(filled_tracker):
    assert filled_tracker.get_expenses_by_category() == [
        {"category": "Food", "total": 1550},
        {"category": "Transport", "total": 200},
    ]


def test_sorted_by_amount_starts_with_largest(filled_tracker):
    amounts = [t.amount for t in filled_tracker.get_sorted_by_amount()]
    assert amounts == [5000, 1200, 350, 200]


def test_category_formatted_is_case_insensitive(filled_tracker):
    assert len(filled_tracker.get_category_formatted("food")) == 2


# ---------- Фільтри ----------

@pytest.mark.parametrize(
    "filters, expected_count",
    [
        ({}, 4),
        ({"transaction_type": "expense"}, 3),
        ({"transaction_type": "income"}, 1),
        ({"category": "food"}, 2),
        ({"category": "Unknown"}, 0),
        ({"month": "2026-08"}, 3),
        ({"month": "2026-09"}, 1),
        ({"month": "2020-01"}, 0),
        ({"transaction_type": "expense", "category": "Food", "month": "2026-08"}, 2),
    ],
)
def test_filtered_transactions_count(filled_tracker, filters, expected_count):
    assert len(filled_tracker.get_filtered_transactions(**filters)) == expected_count


def test_filter_on_empty_tracker_returns_empty_list(tracker):
    assert tracker.get_filtered_transactions(month="2026-08") == []


# ---------- Видалення ----------

def test_delete_transaction_removes_it(tracker):
    tx_id = tracker.add_expense(100, "Food")
    assert tracker.delete_transaction(tx_id) == tx_id
    assert tracker.get_all_transactions() == []


def test_delete_unknown_transaction_raises_not_found(tracker):
    with pytest.raises(TransactionNotFoundError, match="999"):
        tracker.delete_transaction(999)


def test_delete_same_transaction_twice_raises(tracker):
    tx_id = tracker.add_expense(100, "Food")
    tracker.delete_transaction(tx_id)
    with pytest.raises(TransactionNotFoundError):
        tracker.delete_transaction(tx_id)


# ---------- Бюджети ----------

def test_set_budget_and_get_budgets(tracker):
    tracker.set_budget("Food", 1000)
    budgets = tracker.get_budgets()
    assert [(b.category, b.monthly_limit) for b in budgets] == [("Food", 1000)]


def test_set_budget_twice_updates_limit(tracker):
    first_id = tracker.set_budget("Food", 1000)
    assert tracker.set_budget("Food", 3000) == first_id
    assert tracker.get_budgets()[0].monthly_limit == 3000


@pytest.mark.parametrize("bad_limit", [0, -1])
def test_set_budget_non_positive_limit_raises(tracker, bad_limit):
    with pytest.raises(InvalidAmountError):
        tracker.set_budget("Food", bad_limit)


def test_budget_status_shows_current_month_spending(tracker):
    tracker.set_budget("Food", 3000)
    tracker.add_expense(3500, "Food")
    tracker.add_expense(50, "Food", date="2020-01-01")
    status = tracker.get_budget_status()[0]
    assert status.spent == 3500
    assert status.is_exceeded()


def test_budget_status_within_limit(tracker):
    tracker.set_budget("Food", 1000)
    tracker.add_expense(1000, "Food")
    status = tracker.get_budget_status()[0]
    assert not status.is_exceeded()
    assert status.utilization_pct() == 100.0
