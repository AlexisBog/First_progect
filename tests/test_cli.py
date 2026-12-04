import argparse
import csv
import json
from datetime import datetime

import pytest

from expense_tracker.cli import build_parser, positive_float, valid_date, valid_month
from expense_tracker.config import get_settings


# ---------- Валідатори аргументів ----------

@pytest.mark.parametrize("value", ["2024-02-29", "2026-12-31", "2000-01-01"])
def test_valid_date_accepts_real_dates(value):
    assert valid_date(value) == value


@pytest.mark.parametrize("value", ["2023-02-29", "2024-13-45", "вчора", "", "2024-3-5x", "05-03-2024"])
def test_valid_date_rejects_bad_dates(value):
    with pytest.raises(argparse.ArgumentTypeError, match="YYYY-MM-DD"):
        valid_date(value)


@pytest.mark.parametrize("value", ["2024-01", "2026-12"])
def test_valid_month_accepts_real_months(value):
    assert valid_month(value) == value


@pytest.mark.parametrize("value", ["2024-13", "2024-00", "abc", "", "2024-3x"])
def test_valid_month_rejects_bad_months(value):
    with pytest.raises(argparse.ArgumentTypeError, match="YYYY-MM"):
        valid_month(value)


@pytest.mark.parametrize("value, expected", [("1", 1.0), ("0.01", 0.01), ("350.5", 350.5)])
def test_positive_float_accepts_positive_numbers(value, expected):
    assert positive_float(value) == expected


@pytest.mark.parametrize("value", ["0", "-5", "-0.01"])
def test_positive_float_rejects_zero_and_negative(value):
    with pytest.raises(argparse.ArgumentTypeError, match="більшою за 0"):
        positive_float(value)


@pytest.mark.parametrize("value", ["abc", "", "1,5"])
def test_positive_float_rejects_non_numbers(value):
    with pytest.raises(argparse.ArgumentTypeError, match="очікується число"):
        positive_float(value)


def test_build_parser_parses_add_command():
    parser = build_parser("App", "1.0")
    args = parser.parse_args(["add", "expense", "--amount", "10", "--category", "Food"])
    assert (args.command, args.transaction_type, args.amount) == ("add", "expense", 10.0)
    assert args.desc == ""
    assert args.date is None


# ---------- Службові команди ----------

def test_help_exits_with_zero_and_lists_commands(run_cli):
    code, out, _ = run_cli("--help")
    assert code == 0
    for command in ("add", "list", "balance", "report", "delete", "budget", "export"):
        assert command in out


def test_version_shows_version_from_config(run_cli):
    code, out, _ = run_cli("--version")
    assert code == 0
    assert f"v{get_settings()['app_version']}" in out


def test_missing_command_exits_with_error(run_cli):
    code, _, err = run_cli()
    assert code == 2
    assert "required" in err


# ---------- add ----------

def test_add_income_prints_confirmation(run_cli):
    code, out, _ = run_cli("add", "income", "--amount", "5000", "--category", "Salary")
    assert code == 0
    assert "+5000.00" in out
    assert "[Salary]" in out


def test_add_expense_prints_confirmation(run_cli):
    _, out, _ = run_cli("add", "expense", "--amount", "350", "--category", "Food", "--desc", "Обід")
    assert "-350.00" in out
    assert "id=1" in out


def test_add_with_missing_required_option_exits_with_error(run_cli):
    code, _, err = run_cli("add", "expense")
    assert code == 2
    assert "required" in err


def test_add_unknown_type_exits_with_error(run_cli):
    code, _, _ = run_cli("add", "gift", "--amount", "1", "--category", "X")
    assert code == 2


def test_add_non_numeric_amount_exits_with_error(run_cli):
    code, _, err = run_cli("add", "expense", "--amount", "abc", "--category", "Food")
    assert code == 2
    assert "очікується число" in err


@pytest.mark.parametrize("bad_amount", ["-5", "0"])
def test_add_non_positive_amount_is_rejected_and_not_saved(run_cli, bad_amount):
    code, _, err = run_cli("add", "expense", "--amount", bad_amount, "--category", "Food")
    assert code == 2
    assert "більшою за 0" in err
    _, out, _ = run_cli("list")
    assert "Транзакцій не знайдено." in out


@pytest.mark.parametrize("bad_date", ["2024-13-45", "вчора", "2024-3-5x"])
def test_add_invalid_date_is_rejected_and_not_saved(run_cli, bad_date):
    code, _, err = run_cli(
        "add", "expense", "--amount", "10", "--category", "Food", "--date", bad_date
    )
    assert code == 2
    assert "YYYY-MM-DD" in err
    _, out, _ = run_cli("list")
    assert "Транзакцій не знайдено." in out


def test_add_with_date_is_shown_in_list(run_cli):
    run_cli("add", "expense", "--amount", "10", "--category", "Food", "--date", "2026-08-02")
    _, out, _ = run_cli("list")
    assert "2026-08-02" in out


# ---------- list ----------

def test_list_on_empty_database(run_cli):
    _, out, _ = run_cli("list")
    assert "Транзакцій не знайдено." in out


def test_list_shows_ids_and_formatted_transactions(run_cli):
    run_cli("add", "expense", "--amount", "350", "--category", "Food")
    _, out, _ = run_cli("list")
    assert "[1]" in out
    assert "- 350.00 UAH [Food]" in out


def test_list_filter_by_type(run_cli):
    run_cli("add", "income", "--amount", "5000", "--category", "Salary")
    run_cli("add", "expense", "--amount", "350", "--category", "Food")
    _, out, _ = run_cli("list", "--type", "expense")
    assert "Food" in out
    assert "Salary" not in out


def test_list_filter_by_category_is_case_insensitive(run_cli):
    run_cli("add", "expense", "--amount", "10", "--category", "Food")
    run_cli("add", "expense", "--amount", "20", "--category", "Transport")
    _, out, _ = run_cli("list", "--category", "food")
    assert "Food" in out
    assert "Transport" not in out


def test_list_filter_by_month(run_cli):
    run_cli("add", "expense", "--amount", "10", "--category", "Aug", "--date", "2026-08-10")
    run_cli("add", "expense", "--amount", "20", "--category", "Sep", "--date", "2026-09-10")
    _, out, _ = run_cli("list", "--month", "2026-08")
    assert "Aug" in out
    assert "Sep" not in out


def test_list_filter_without_matches_says_nothing_found(run_cli):
    run_cli("add", "expense", "--amount", "10", "--category", "Food")
    _, out, _ = run_cli("list", "--category", "Unknown")
    assert "Транзакцій не знайдено." in out


@pytest.mark.parametrize("command", ["list", "report"])
@pytest.mark.parametrize("bad_month", ["2024-13", "abc", "2024-3x"])
def test_invalid_month_is_rejected(run_cli, command, bad_month):
    code, _, err = run_cli(command, "--month", bad_month)
    assert code == 2
    assert "YYYY-MM" in err


# ---------- balance / report ----------

def test_balance_on_empty_database_is_zero(run_cli):
    _, out, _ = run_cli("balance")
    assert "Баланс: 0.00" in out


def test_balance_after_income_and_expense(run_cli):
    run_cli("add", "income", "--amount", "5000", "--category", "Salary")
    run_cli("add", "expense", "--amount", "350", "--category", "Food")
    _, out, _ = run_cli("balance")
    assert "4650.00" in out


def test_report_for_given_month(run_cli):
    run_cli("add", "income", "--amount", "5000", "--category", "Salary", "--date", "2026-08-01")
    run_cli("add", "expense", "--amount", "350", "--category", "Food", "--date", "2026-08-02")
    run_cli("add", "expense", "--amount", "999", "--category", "Food", "--date", "2026-09-02")
    _, out, _ = run_cli("report", "--month", "2026-08")
    assert "Звіт за 2026-08" in out
    assert "Доходи:  +5000.00" in out
    assert "Витрати: -350.00" in out
    assert "Баланс:   4650.00" in out


def test_report_without_month_uses_current_month(run_cli):
    run_cli("add", "expense", "--amount", "100", "--category", "Food")
    _, out, _ = run_cli("report")
    assert f"Звіт за {datetime.now():%Y-%m}" in out
    assert "Витрати: -100.00" in out


def test_report_for_month_without_transactions_is_all_zero(run_cli):
    _, out, _ = run_cli("report", "--month", "2020-01")
    assert "Доходи:  +0.00" in out
    assert "Витрати: -0.00" in out


# ---------- delete ----------

def test_delete_existing_transaction(run_cli):
    run_cli("add", "expense", "--amount", "10", "--category", "Food")
    _, out, _ = run_cli("delete", "--id", "1")
    assert "видалено" in out
    _, out, _ = run_cli("list")
    assert "Транзакцій не знайдено." in out


def test_delete_unknown_transaction_prints_error(run_cli):
    code, out, _ = run_cli("delete", "--id", "999")
    assert code == 0
    assert "Помилка" in out
    assert "не знайдено" in out


def test_delete_requires_integer_id(run_cli):
    code, _, _ = run_cli("delete", "--id", "abc")
    assert code == 2


# ---------- budget ----------

def test_budget_set_prints_limit(run_cli):
    _, out, _ = run_cli("budget", "set", "--category", "Food", "--limit", "1000")
    assert "Food" in out
    assert "1000.00" in out


@pytest.mark.parametrize("bad_limit", ["-1", "0"])
def test_budget_set_non_positive_limit_is_rejected(run_cli, bad_limit):
    code, _, err = run_cli("budget", "set", "--category", "Food", "--limit", bad_limit)
    assert code == 2
    assert "більшою за 0" in err


def test_budget_show_without_budgets(run_cli):
    _, out, _ = run_cli("budget", "show")
    assert "Бюджети ще не встановлено." in out


@pytest.mark.parametrize(
    "spent, expected_mark",
    [
        (100, "✅"),
        (900, "близько до ліміту"),
        (1000, "близько до ліміту"),
        (1200, "перевищено"),
    ],
)
def test_budget_show_status_marks(run_cli, spent, expected_mark):
    run_cli("budget", "set", "--category", "Food", "--limit", "1000")
    run_cli("add", "expense", "--amount", str(spent), "--category", "Food")
    _, out, _ = run_cli("budget", "show")
    assert expected_mark in out


def test_budget_requires_subcommand(run_cli):
    code, _, _ = run_cli("budget")
    assert code == 2


# ---------- export ----------

def test_export_csv(run_cli, export_dir):
    run_cli("add", "expense", "--amount", "350", "--category", "Food", "--desc", "Обід")
    _, out, _ = run_cli("export", "--format", "csv")
    assert "Експортовано" in out
    with open(next(export_dir.glob("*.csv")), encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert rows[0]["description"] == "Обід"


def test_export_json(run_cli, export_dir):
    run_cli("add", "expense", "--amount", "350", "--category", "Food")
    run_cli("export", "--format", "json")
    data = json.loads(next(export_dir.glob("*.json")).read_text(encoding="utf-8"))
    assert data[0]["amount"] == 350.0


def test_export_defaults_to_csv(run_cli, export_dir):
    run_cli("export")
    assert len(list(export_dir.glob("*.csv"))) == 1


def test_export_unknown_format_is_rejected(run_cli, export_dir):
    code, _, _ = run_cli("export", "--format", "xml")
    assert code == 2
    assert not export_dir.exists()
