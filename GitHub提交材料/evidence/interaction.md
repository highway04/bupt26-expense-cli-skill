# 关键交互摘录

## 第一次作业｜新会话试用

**任务输入节选**

> $expense-cli-change-review
>
> 这是已授权的第一次作业实际试用。先读取仓库 Skill（如果没有自动列出，可直接读 .agents/skills/expense-cli-change-review/SKILL.md），在可见回复中按它确认验收条件、拟改文件和要复验的旧命令，再动手。只改 ledger.py 和 tests/test_ledger.py。

工具成功读出了仓库中的 Skill 1.0。会话在首次写入前给出以下回复：

> 验收条件我按此执行：`summary --month YYYY-MM` 对有效月份按月汇总，用 `Decimal` 输出两位小数；严格限制年份为 `0001–9999` 且月份为 `01–12`。临时账本中，2026-11 的 10.10 与 2.20 应输出 `12.30`，无记录的 2026-10 应输出 `0.00`，2026-13 应报错并以 2 退出。月份筛选逻辑放在命令实现中。拟改文件只有 `ledger.py` 和 `tests/test_ledger.py`。旧行为复验为原有 `add` 写入金额规范化、`list` 保持记录顺序，以及空账本 `list` 输出空数组；先仅新增 summary 测试并运行，确认因命令缺失而失败后再实现。

随后，工具先写入三项新测试并运行。日志显示旧测试通过，新增测试因 `summary` 命令缺失而失败。加上实现与年份边界测试后复跑，7 项通过。[失败原始输出](02-summary-before.txt) · [复跑原始输出](03-summary-after.txt) · [代码差异](summary.patch)
