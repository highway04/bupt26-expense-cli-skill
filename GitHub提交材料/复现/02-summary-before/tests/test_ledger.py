import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


LEDGER = Path(__file__).resolve().parents[1] / "ledger.py"


class LedgerCliTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.data = self.directory / "ledger.json"

    def run_cli(self, *arguments):
        return subprocess.run(
            [sys.executable, "-X", "utf8", str(LEDGER), "--data", str(self.data), *arguments],
            capture_output=True,
            encoding="utf-8",
            timeout=10,
        )

    def add_expense(self, date, amount, category, note=""):
        result = self.run_cli(
            "add", "--date", date, "--amount", amount, "--category", category, "--note", note
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_list_before_first_expense(self):
        result = self.run_cli("list")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), [])
        self.assertFalse(self.data.exists())

    def test_add_persists_and_list_keeps_order(self):
        self.add_expense("2026-11-02", "10.1", "餐饮", '午餐, "套餐"')
        self.add_expense("2026-11-06", "2.20", "交通")
        expected = [
            {"date": "2026-11-02", "amount": "10.10", "category": "餐饮", "note": '午餐, "套餐"'},
            {"date": "2026-11-06", "amount": "2.20", "category": "交通", "note": ""},
        ]
        result = self.run_cli("list")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), expected)
        self.assertEqual(json.loads(self.data.read_text(encoding="utf-8")), expected)

    def test_add_rejects_invalid_amount_before_writing(self):
        result = self.run_cli("add", "--date", "2026-11-02", "--amount", "0", "--category", "餐饮")
        self.assertEqual(result.returncode, 2)
        self.assertIn("amount must be positive", result.stderr)
        self.assertFalse(self.data.exists())

    def test_summary_totals_only_the_requested_month(self):
        self.add_expense("2026-11-02", "10.10", "餐饮")
        self.add_expense("2026-11-06", "2.20", "交通")
        self.add_expense("2026-12-01", "5.00", "其他")

        result = self.run_cli("summary", "--month", "2026-11")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "12.30\n")

    def test_summary_returns_zero_for_month_without_expenses(self):
        self.add_expense("2026-11-02", "10.10", "餐饮")

        result = self.run_cli("summary", "--month", "2026-10")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "0.00\n")

    def test_summary_rejects_invalid_month(self):
        result = self.run_cli("summary", "--month", "2026-13")

        self.assertEqual(result.returncode, 2)
        self.assertIn("month must be a valid YYYY-MM", result.stderr)
