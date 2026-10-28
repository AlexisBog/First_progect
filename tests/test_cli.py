import contextlib
import csv
import io
import json
import sys
from unittest import mock

import main as app
from tests.base import TempDBTestCase


class CLITests(TempDBTestCase):
    def run_cli(self, *argv):
        out = io.StringIO()
        err = io.StringIO()
        code = 0
        with mock.patch.object(sys, "argv", ["main.py", *argv]), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                app.main()
            except SystemExit as e:
                code = e.code
        return code, out.getvalue(), err.getvalue()

    def test_help_and_version(self):
        code, out, _ = self.run_cli("--help")
        self.assertEqual(code, 0)
        self.assertIn("add", out)
        code, out, _ = self.run_cli("--version")
        self.assertEqual(code, 0)
        self.assertIn("v0.3.0", out)

    def test_add_income_and_expense(self):
        _, out, _ = self.run_cli("add", "income", "--amount", "5000", "--category", "Salary")
        self.assertIn("+5000.00", out)
        _, out, _ = self.run_cli("add", "expense", "--amount", "350", "--category", "Food",
                                 "--desc", "Обід")
        self.assertIn("-350.00", out)

    def test_argparse_errors(self):
        code, _, err = self.run_cli("add", "expense", "--amount", "abc", "--category", "Food")
        self.assertEqual(code, 2)
        self.assertIn("--amount", err)
        self.assertIn("очікується число", err)
        code, _, err = self.run_cli("add", "expense")
        self.assertEqual(code, 2)
        self.assertIn("required", err)
        code, _, _ = self.run_cli("add", "gift", "--amount", "1", "--category", "X")
        self.assertEqual(code, 2)

    def test_non_positive_amount_rejected(self):
        for bad in ("-5", "0"):
            code, _, err = self.run_cli("add", "expense", "--amount", bad, "--category", "Food")
            self.assertEqual(code, 2)
            self.assertIn("більшою за 0", err)
        _, out, _ = self.run_cli("list")
        self.assertIn("не знайдено", out)

    def test_invalid_date_rejected(self):
        for bad in ("2024-13-45", "вчора", "2024-3-5x"):
            code, _, err = self.run_cli(
                "add", "expense", "--amount", "10", "--category", "Food", "--date", bad
            )
            self.assertEqual(code, 2)
            self.assertIn("YYYY-MM-DD", err)
        _, out, _ = self.run_cli("list")
        self.assertIn("не знайдено", out)

    def test_invalid_month_rejected(self):
        for cmd in ("list", "report"):
            for bad in ("2024-13", "abc", "2024-3x"):
                code, _, err = self.run_cli(cmd, "--month", bad)
                self.assertEqual(code, 2)
                self.assertIn("YYYY-MM", err)

    def test_list_balance_report(self):
        self.run_cli("add", "income", "--amount", "5000", "--category", "Salary")
        self.run_cli("add", "expense", "--amount", "350", "--category", "Food")
        _, out, _ = self.run_cli("list", "--type", "expense")
        self.assertIn("Food", out)
        self.assertNotIn("Salary", out)
        _, out, _ = self.run_cli("balance")
        self.assertIn("4650.00", out)
        _, out, _ = self.run_cli("report")
        self.assertIn("Доходи:  +5000.00", out)
        self.assertIn("Баланс:   4650.00", out)

    def test_budget_commands(self):
        _, out, _ = self.run_cli("budget", "set", "--category", "Food", "--limit", "1000")
        self.assertIn("1000.00", out)
        self.run_cli("add", "expense", "--amount", "1200", "--category", "Food")
        _, out, _ = self.run_cli("budget", "show")
        self.assertIn("перевищено", out)
        code, _, err = self.run_cli("budget", "set", "--category", "Food", "--limit", "-1")
        self.assertEqual(code, 2)
        self.assertIn("більшою за 0", err)

    def test_delete(self):
        self.run_cli("add", "expense", "--amount", "10", "--category", "Food")
        _, out, _ = self.run_cli("delete", "--id", "1")
        self.assertIn("видалено", out)
        _, out, _ = self.run_cli("delete", "--id", "999")
        self.assertIn("не знайдено", out)

    def test_export_csv_and_json(self):
        self.run_cli("add", "expense", "--amount", "350", "--category", "Food", "--desc", "Обід")
        export_dir = self.tmp_path / "exports"
        settings = {**REAL_SETTINGS(), "export_dir": str(export_dir)}
        with mock.patch.object(app, "get_settings", return_value=settings):
            _, out, _ = self.run_cli("export", "--format", "csv")
            self.assertIn("Експортовано", out)
            self.run_cli("export", "--format", "json")

        csv_file = next(export_dir.glob("*.csv"))
        with open(csv_file, encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(rows[0]["description"], "Обід")
        json_file = next(export_dir.glob("*.json"))
        with open(json_file, encoding="utf-8") as f:
            self.assertEqual(json.load(f)[0]["amount"], 350.0)


REAL_SETTINGS = app.get_settings
