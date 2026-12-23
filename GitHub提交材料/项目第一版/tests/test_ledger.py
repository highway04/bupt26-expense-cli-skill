import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


# 找到这份测试所在项目目录里的命令行程序，后面每个用例都会启动它。
LEDGER = Path(__file__).resolve().parents[1] / "ledger.py"


class LedgerCliTests(unittest.TestCase):
    def setUp(self):
        # 每项测试用独立的临时目录和账本，避免测试之间互相影响。
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.data = self.directory / "ledger.json"
        print(f"\n本次测试的临时账本：{self.data}", flush=True)

    def run_cli(self, *arguments):
        # 用当前 Python 启动真实的 ledger.py 子进程，并传入临时账本路径。
        # 用环境变量设置 UTF-8，避免 PyCharm 调试器错误处理 -X 参数。
        # 捕获输出后，测试可以检查程序打印内容、错误信息和退出码。
        environment = os.environ.copy()
        environment["PYTHONIOENCODING"] = "utf-8"
        return subprocess.run(
            [sys.executable, str(LEDGER), "--data", str(self.data), *arguments],
            capture_output=True,
            encoding="utf-8",
            env=environment,
            timeout=10,
        )

    def add_expense(self, date, amount, category, note=""):
        # 通过用户实际使用的 add 命令准备测试账目。
        arguments = ["add", "--date", date, "--amount", amount, "--category", category]
        if note:
            # 空备注不传 --note。ledger.py 的默认备注本来就是空字符串，
            # 这样也避免 PyCharm 调试器丢掉空参数后留下没有值的 --note。
            arguments.extend(("--note", note))
        result = self.run_cli(*arguments)
        self.assertEqual(result.returncode, 0, result.stderr)

    def report_result(self, purpose, test_case, result):
        # 断言全部通过后，按目的、用例和结果三部分打印说明。
        print(f"测试目的：{purpose}", flush=True)
        print(f"测试用例：{test_case}", flush=True)
        print(f"测试结果：{result}", flush=True)

    def test_list_before_first_expense(self):
        # 账本还不存在时，list 应成功输出空数组，也不应创建账本文件。
        result = self.run_cli("list")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), [])
        self.assertFalse(self.data.exists())
        self.report_result(
            "确认没有账目时仍能正常查询，且不会凭空创建账本文件。",
            "不创建 ledger.json，运行 list。",
            "通过，退出码为 0，输出 []，ledger.json 不存在。",
        )

    def test_add_persists_and_list_keeps_order(self):
        # 添加两笔账，检查金额补齐两位小数、备注保留原样且查询顺序不变。
        # 同时确认 list 的结果和实际写入 JSON 文件的内容一致。
        self.add_expense("2026-11-02", "10.1", "餐饮", '午餐, "套餐"')
        self.add_expense("2026-11-06", "2.20", "交通")
        expected = [
            {"date": "2026-11-02", "amount": "10.10", "category": "餐饮", "note": '午餐, "套餐"'},
            {"date": "2026-11-06", "amount": "2.20", "category": "交通", "note": ""},
        ]
        result = self.run_cli("list")
        self.assertEqual(result.returncode, 0, result.stderr)
        actual = json.loads(result.stdout)
        self.assertEqual(actual, expected)
        self.assertEqual(json.loads(self.data.read_text(encoding="utf-8")), expected)
        self.report_result(
            "确认新增账目会持久化，金额格式正确，备注和记录顺序保留。",
            '添加 10.1 元餐饮和 2.20 元交通，再运行 list。',
            f"通过，退出码为 0，读回金额为 {actual[0]['amount']}、{actual[1]['amount']}，JSON 与预期一致。",
        )

    def test_add_rejects_invalid_amount_before_writing(self):
        # 金额为 0 时应由命令行参数校验拒绝，退出码为 2，且不写账本。
        result = self.run_cli("add", "--date", "2026-11-02", "--amount", "0", "--category", "餐饮")
        self.assertEqual(result.returncode, 2)
        self.assertIn("amount must be positive", result.stderr)
        self.assertFalse(self.data.exists())
        self.report_result(
            "确认无效金额会被拒绝，并且不会写入账本。",
            '尝试添加金额为 0 的餐饮账目。',
            f"通过，退出码为 {result.returncode}，提示金额必须为正数，账本未创建。",
        )

    def test_summary_totals_only_the_requested_month(self):
        # 准备 11 月两笔和 12 月一笔，确认汇总只计入指定月份的金额。
        self.add_expense("2026-11-02", "10.10", "餐饮")
        self.add_expense("2026-11-06", "2.20", "交通")
        self.add_expense("2026-12-01", "5.00", "其他")

        result = self.run_cli("summary", "--month", "2026-11")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "12.30\n")
        self.report_result(
            "确认月度汇总只计算指定月份，跨月账目不会混入。",
            "添加 11 月 10.10 元和 2.20 元、12 月 5.00 元，查询 2026-11。",
            f"通过，退出码为 {result.returncode}，实际输出 {result.stdout.strip()}，预期为 12.30。",
        )

    def test_summary_returns_zero_for_month_without_expenses(self):
        # 账本里有其他月份的支出时，查询空月份仍应输出 0.00。
        self.add_expense("2026-11-02", "10.10", "餐饮")

        result = self.run_cli("summary", "--month", "2026-10")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "0.00\n")
        self.report_result(
            "确认没有支出的月份会返回零金额，而不是报错。",
            "账本中只有 2026-11 的支出，查询 2026-10。",
            f"通过，退出码为 {result.returncode}，实际输出 {result.stdout.strip()}，预期为 0.00。",
        )

    def test_summary_accepts_year_boundaries(self):
        # 年份范围包含 0001 和 9999，这两个边界月份都应被接受。
        for month in ("0001-01", "9999-12"):
            with self.subTest(month=month):
                result = self.run_cli("summary", "--month", month)

                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, "0.00\n")
                self.report_result(
                    "确认允许的年份范围包含最小值 0001 和最大值 9999。",
                    f"查询边界月份 {month}。",
                    f"通过，退出码为 {result.returncode}，实际输出 {result.stdout.strip()}。",
                )

    def test_summary_rejects_invalid_month(self):
        # 拒绝不存在的 13 月、0 年、五位数年份和未补零的月份格式。
        for month in ("2026-13", "0000-01", "10000-01", "2026-1"):
            with self.subTest(month=month):
                result = self.run_cli("summary", "--month", month)

                self.assertEqual(result.returncode, 2)
                self.assertIn("month must be a valid YYYY-MM", result.stderr)
                self.report_result(
                    "确认不存在或格式错误的月份会被输入校验拒绝。",
                    f"查询无效月份 {month}。",
                    f"通过，退出码为 {result.returncode}，错误提示为 YYYY-MM 格式无效。",
                )
