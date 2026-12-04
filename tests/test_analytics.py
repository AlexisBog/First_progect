import pytest

from expense_tracker import analytics


def test_get_expenses_returns_only_expenses(sample_transactions):
    result = analytics.get_expenses(sample_transactions)
    assert [t.id for t in result] == [1, 3]


def test_get_incomes_returns_only_incomes(sample_transactions):
    result = analytics.get_incomes(sample_transactions)
    assert [t.id for t in result] == [2]


def test_total_amount_sums_amounts(sample_transactions):
    assert analytics.total_amount(sample_transactions) == 6250


def test_total_amount_of_empty_list_is_zero():
    assert analytics.total_amount([]) == 0.0


def test_total_amount_float_precision(expense):
    expense.amount = 0.1
    assert analytics.total_amount([expense, expense, expense]) == pytest.approx(0.3)


def test_sorted_by_amount_desc(sample_transactions):
    amounts = [t.amount for t in analytics.sorted_by_amount_desc(sample_transactions)]
    assert amounts == [5000, 900, 350]


def test_sorted_by_amount_does_not_modify_input(sample_transactions):
    original = list(sample_transactions)
    analytics.sorted_by_amount_desc(sample_transactions)
    assert sample_transactions == original


def test_formatted_by_category_is_case_insensitive(sample_transactions):
    result = analytics.formatted_by_category(sample_transactions, "FOOD")
    assert result == [
        "- 350.00 UAH [Food] 2024-03-15",
        "- 900.00 UAH [Food] 2024-03-20",
    ]


def test_formatted_by_category_unknown_category_returns_empty(sample_transactions):
    assert analytics.formatted_by_category(sample_transactions, "Travel") == []


def test_build_report_totals(sample_transactions):
    report = analytics.build_report(sample_transactions)
    assert report == {
        "total_incomes": 5000,
        "total_expenses": 1250,
        "balance": 3750,
    }


def test_build_report_empty_list_is_all_zero():
    assert analytics.build_report([]) == {
        "total_incomes": 0.0,
        "total_expenses": 0.0,
        "balance": 0.0,
    }


def test_build_report_negative_balance(expense):
    assert analytics.build_report([expense])["balance"] == -350
