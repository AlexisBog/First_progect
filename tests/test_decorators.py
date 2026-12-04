import logging

import pytest

from expense_tracker.decorators import currency_aware, log_transaction, validate_amount


@validate_amount
def _echo_amount(amount, label=""):
    return amount


@pytest.mark.parametrize("amount", [1, 0.01, 1_000_000, 10.5])
def test_validate_amount_passes_valid_values_through(amount):
    assert _echo_amount(amount) == amount


@pytest.mark.parametrize("amount", [0, -1, -0.01, "10", None, True, [5]])
def test_validate_amount_rejects_invalid_values(amount):
    assert _echo_amount(amount) is None


def test_validate_amount_works_with_keyword_argument():
    assert _echo_amount(amount=5, label="x") == 5
    assert _echo_amount(amount=-5, label="x") is None


def test_validate_amount_logs_warning(enable_logging, caplog):
    with caplog.at_level(logging.WARNING, logger="ExpenseTracker"):
        _echo_amount(-5)
    assert "сума має бути > 0" in caplog.text
    assert "_echo_amount" in caplog.text


def test_decorators_preserve_function_name_and_docstring():
    @log_transaction
    @validate_amount
    def add_something(amount):
        """Документація."""
        return amount

    assert add_something.__name__ == "add_something"
    assert add_something.__doc__ == "Документація."


def test_log_transaction_returns_function_result():
    @log_transaction
    def pay(amount, category):
        return "ok"

    assert pay(100, "Food") == "ok"


def test_log_transaction_writes_info_with_arguments(enable_logging, caplog):
    @log_transaction
    def pay(amount, category):
        return "ok"

    with caplog.at_level(logging.INFO, logger="ExpenseTracker"):
        pay(100, category="Food")

    assert "pay" in caplog.text
    assert "сума=100" in caplog.text
    assert "категорія='Food'" in caplog.text


def test_log_transaction_does_not_hide_exceptions(enable_logging, caplog):
    @log_transaction
    def broken(amount):
        raise RuntimeError("boom")

    with caplog.at_level(logging.INFO, logger="ExpenseTracker"):
        with pytest.raises(RuntimeError, match="boom"):
            broken(1)
    assert "broken" not in caplog.text


def test_currency_aware_calls_function_unchanged():
    @currency_aware("USD")
    def double(x):
        return x * 2

    assert double(4) == 8


def test_currency_aware_logs_base_currency(enable_logging, caplog):
    @currency_aware("USD")
    def noop():
        return None

    with caplog.at_level(logging.DEBUG, logger="ExpenseTracker"):
        noop()
    assert "USD" in caplog.text


def test_currency_aware_default_currency_is_uah(enable_logging, caplog):
    @currency_aware()
    def noop():
        return None

    with caplog.at_level(logging.DEBUG, logger="ExpenseTracker"):
        noop()
    assert "UAH" in caplog.text
