# 科学单位与量纲审计

把单位、数值和目标单位填进 checks。大小写有意义，复合单位用乘号 *、除号 /、指数 ^ 表示。每个操作数都给标准不确定度 u，或全部省略。

在本目录运行，使用 Python 3.12。只需要 Python 标准库。示例为合成数据。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe scripts/audit.py examples/synthetic.json --out reports/demo
.\.venv\Scripts\python.exe scripts/audit.py examples/review.json
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

2 MW 持续 30 分钟等于 1000 kWh。600 kg/m³ 等于 0.6 g/cm³。把后者填成 600 会得到量纲正确、数值不符的提示。

第一条审计命令会写入 report.md 和 report.json。再次运行时请换新目录。第二条故意触发复核并返回 1。返回 0 表示指定范围内没有发现，2 表示输入或运行失败。请按[字段与算法](references/method.md)准备 UTF-8 JSON，保留原始记录和单位。报告中的数组下标从 0 开始。

**动手验证**。把半小时改成 15 分钟，先预测正确电量，再看报告。独立误差的一阶传播不适合有显著相关性的输入。

把整个 `scientific-units-auditor` 文件夹放进项目的 `.agents/skills/`，开启新会话后可用 `$scientific-units-auditor` 指定本技能，附上本地路径和所用环境。不要把未脱敏的数据或报告发到公共仓库。[英文说明与 Linux 命令](README.md)
