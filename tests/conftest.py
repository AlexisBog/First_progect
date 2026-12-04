"""Спільні фікстури для всіх тестів."""

import logging
import sys
from datetime import date

import pytest

from expense_tracker import database
from expense_tracker.entities import Transaction, TransactionType
from expense_tracker.tracker import ExpenseTracker


@pytest.fixture(autouse=True)
def _silence_logging():
    """Тести не пишуть у справжній logs/app.log."""
    logging.disable(logging.CRITICAL)
    yield
    logging.disable(logging.NOTSET)


@pytest.fixture
def enable_logging():
    """Вмикає логування для тестів із caplog, але не дає писати у справжній logs/app.log."""
    root = logging.getLogger()
    file_handlers = [h for h in root.handlers if isinstance(h, logging.FileHandler)]
    for handler in file_handlers:
        root.removeHandler(handler)
    logging.disable(logging.NOTSET)
    yield
    for handler in file_handlers:
        root.addHandler(handler)


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """Порожня тимчасова база: справжній expense_tracker.db не чіпається."""
    db_path = tmp_path / "test.db"
    monkeypatch.setattr(database, "get_db_path", lambda: db_path)
    return db_path


@pytest.fixture
def tracker(temp_db):
    """Свіжий ExpenseTracker із порожньою базою."""
    return ExpenseTracker()


@pytest.fixture
def user_id(tracker):
    return tracker.user_id


@pytest.fixture
def filled_tracker(tracker):
    """Трекер із набором транзакцій у серпні та вересні 2026.

    Доходи: 5000. Витрати: 350 + 1200 (Food), 200 (Transport). Баланс: 3250.
    """
    tracker.add_income(5000, "Salary", "Зарплата", date="2026-08-01")
    tracker.add_expense(350, "Food", "Обід", date="2026-08-02")
    tracker.add_expense(1200, "Food", date="2026-08-15")
    tracker.add_expense(200, "Transport", date="2026-09-02")
    return tracker


@pytest.fixture
def expense():
    return Transaction(350, TransactionType.EXPENSE, "Food", date(2024, 3, 15), "Обід", id=1)


@pytest.fixture
def income():
    return Transaction(5000, TransactionType.INCOME, "Salary", date(2024, 3, 15), id=2)


@pytest.fixture
def sample_transactions(expense, income):
    """Два записи з фікстур + ще одна витрата в категорії Food."""
    extra = Transaction(900, TransactionType.EXPENSE, "Food", date(2024, 3, 20), id=3)
    return [expense, income, extra]


@pytest.fixture
def run_cli(temp_db, monkeypatch, capsys):
    """Запускає main() з аргументами і повертає (код_виходу, stdout, stderr)."""
    import main as app

    def _run(*argv):
        monkeypatch.setattr(sys, "argv", ["main.py", *argv])
        code = 0
        try:
            app.main()
        except SystemExit as exc:
            code = exc.code
        captured = capsys.readouterr()
        return code, captured.out, captured.err

    return _run


@pytest.fixture
def export_dir(tmp_path, monkeypatch):
    """Перенаправляє експорт CLI у тимчасову папку."""
    import main as app

    real_get_settings = app.get_settings
    directory = tmp_path / "exports"
    monkeypatch.setattr(
        app, "get_settings", lambda: {**real_get_settings(), "export_dir": str(directory)}
    )
    return directory