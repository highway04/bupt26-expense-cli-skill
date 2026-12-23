# 第一次作业提交材料

本文件夹可作为独立的 GitHub 仓库内容，也可按需复制到现有仓库。

## 正式提交

- [说明文档](docs/作业一.md)，介绍开发任务、Skill 定制原因、实际使用和检查结果。
- [Skill 文件](.agents/skills/expense-cli-change-review/SKILL.md)，项目定制的 expense-cli-change-review 规则。

## 代码与复核材料

- [项目第一版](项目第一版/)，包含月度汇总程序和完整测试。
- [交互、差异和原测试记录](evidence/)，对应说明文档里的实际过程和结果。
- [复现快照](复现/)，可重跑基线测试和 summary 实现前的测试。

在仓库根目录的 PowerShell 执行以下命令运行测试：

    Set-Location '.\项目第一版'
    python -m unittest discover -s tests -v
    $LASTEXITCODE

预期 7 项测试通过，退出码为 0。每项通过的测试会显示测试目的、测试用例和测试结果。
