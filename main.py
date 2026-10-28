from datetime import datetime

from expense_tracker import analytics
from expense_tracker.cli import build_parser
from expense_tracker.config import get_settings
from expense_tracker.export import export_transactions
from expense_tracker.exceptions import DataStorageError, InvalidAmountError, TransactionNotFoundError
from expense_tracker.logger import configure_logging
from expense_tracker.tracker import ExpenseTracker


def main():
    settings = get_settings()
    configure_logging(settings["log_level"])
    parser = build_parser(settings["app_name"], settings["app_version"])
    args = parser.parse_args()

    tracker = ExpenseTracker()
    currency = settings["base_currency"]

    try:
        if args.command == "add":
            if args.transaction_type == "income":
                result = tracker.add_income(args.amount, args.category, args.desc, date=args.date)
            else:
                result = tracker.add_expense(args.amount, args.category, args.desc, date=args.date)

            if result is None:
                print("⚠️ Сума має бути додатним числом. Транзакцію не додано.")
            else:
                sign = "+" if args.transaction_type == "income" else "-"
                print(f"✅ {sign}{args.amount:.2f} {currency} [{args.category}] додано (id={result})")

        elif args.command == "list":
            transactions = tracker.get_filtered_transactions(
                transaction_type=args.transaction_type,
                category=args.category,
                month=args.month,
            )
            if not transactions:
                print("Транзакцій не знайдено.")
            else:
                for t in transactions:
                    print(f"[{t.id}] {t.formatted()}")

        elif args.command == "balance":
            balance = tracker.calculate_balance()
            print(f"Баланс: {balance:.2f} {currency}")

        elif args.command == "report":
            month = args.month or datetime.now().strftime("%Y-%m")
            transactions = tracker.get_filtered_transactions(month=month)
            report = analytics.build_report(transactions)

            print(f"Звіт за {month}")
            print(f"Доходи:  +{report['total_incomes']:.2f} {currency}")
            print(f"Витрати: -{report['total_expenses']:.2f} {currency}")
            print(f"Баланс:   {report['balance']:.2f} {currency}")

        elif args.command == "delete":
            tracker.delete_transaction(args.id)
            print(f"🗑️  Транзакцію #{args.id} видалено")

        elif args.command == "budget":
            if args.budget_command == "set":
                tracker.set_budget(args.category, args.limit)
                print(f"📌 Ліміт для '{args.category}': {args.limit:.2f} {currency}")

            elif args.budget_command == "show":
                statuses = tracker.get_budget_status()
                if not statuses:
                    print("Бюджети ще не встановлено.")
                for b in statuses:
                    if b.is_exceeded():
                        mark = "⚠️ перевищено"
                    elif b.utilization_pct() >= settings["warn_budget_pct"]:
                        mark = "🟡 близько до ліміту"
                    else:
                        mark = "✅"
                    print(
                        f"{b.category:<12}: {b.spent:.2f} / {b.monthly_limit:.2f} {currency} "
                        f"({b.utilization_pct():.0f}%) {mark}"
                    )

        elif args.command == "export":
            path = export_transactions(tracker.get_all_transactions(), args.format, settings["export_dir"])
            print(f"📤 Експортовано у {path}")

    except InvalidAmountError as e:
        print(f"Помилка: {e}")
    except TransactionNotFoundError as e:
        print(f"Помилка: {e}")
    except DataStorageError as e:
        print(f"Помилка бази даних: {e}")


if __name__ == "__main__":
    main()
