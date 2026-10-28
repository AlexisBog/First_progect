import argparse
from datetime import datetime
from enum import Enum

from .entities import TransactionType


class ExportFormat(Enum):
    CSV = "csv"
    JSON = "json"


def valid_date(value: str) -> str:
    """Перевіряє, що дата у форматі YYYY-MM-DD."""
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"невірна дата '{value}', очікується YYYY-MM-DD"
        )
    return value


def valid_month(value: str) -> str:
    """Перевіряє, що місяць у форматі YYYY-MM."""
    try:
        datetime.strptime(value, "%Y-%m")
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"невірний місяць '{value}', очікується YYYY-MM"
        )
    return value


def positive_float(value: str) -> float:
    """Перевіряє, що число додатне."""
    try:
        number = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"очікується число, отримано '{value}'")
    if number <= 0:
        raise argparse.ArgumentTypeError(
            f"сума повинна бути більшою за 0, отримано {number}"
        )
    return number


def build_parser(app_name: str, app_version: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="expense-tracker",
        description=f"{app_name} — облік доходів і витрат",
        epilog="Приклад: python main.py add expense --amount 350 --category Food",
    )
    parser.add_argument("--version", action="version", version=f"{app_name} v{app_version}")

    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")
    subparsers.required = True

    add_parser = subparsers.add_parser("add", help="Додати транзакцію")
    add_parser.add_argument(
        "transaction_type",
        choices=[t.value for t in TransactionType],
        help="Тип: income або expense",
    )
    add_parser.add_argument(
        "--amount", type=positive_float, required=True, help="Сума (додатне число)"
    )
    add_parser.add_argument("--category", required=True, help="Категорія")
    add_parser.add_argument("--desc", default="", help="Опис (необов'язково)")
    add_parser.add_argument(
        "--date",
        type=valid_date,
        metavar="YYYY-MM-DD",
        help="Дата (за замовчуванням: сьогодні)",
    )

    list_parser = subparsers.add_parser("list", help="Переглянути транзакції")
    list_parser.add_argument(
        "--type",
        dest="transaction_type",
        choices=[t.value for t in TransactionType],
        help="Фільтр за типом",
    )
    list_parser.add_argument("--category", help="Фільтр за категорією")
    list_parser.add_argument(
        "--month", type=valid_month, metavar="YYYY-MM", help="Фільтр за місяцем"
    )

    subparsers.add_parser("balance", help="Показати поточний баланс")

    report_parser = subparsers.add_parser("report", help="Місячний звіт")
    report_parser.add_argument(
        "--month",
        type=valid_month,
        metavar="YYYY-MM",
        help="Місяць звіту (за замовчуванням: поточний)",
    )

    delete_parser = subparsers.add_parser("delete", help="Видалити транзакцію")
    delete_parser.add_argument("--id", type=int, required=True, help="ID транзакції")

    budget_parser = subparsers.add_parser("budget", help="Керування бюджетом")
    budget_sub = budget_parser.add_subparsers(dest="budget_command", metavar="SUBCOMMAND")
    budget_sub.required = True

    budget_set = budget_sub.add_parser("set", help="Встановити ліміт")
    budget_set.add_argument("--category", required=True, help="Категорія")
    budget_set.add_argument(
        "--limit", type=positive_float, required=True, help="Місячний ліміт"
    )

    budget_sub.add_parser("show", help="Переглянути бюджети та використання")

    export_parser = subparsers.add_parser("export", help="Експортувати дані")
    export_parser.add_argument(
        "--format",
        choices=[f.value for f in ExportFormat],
        default=ExportFormat.CSV.value,
        help="Формат (за замовчуванням: csv)",
    )

    return parser
