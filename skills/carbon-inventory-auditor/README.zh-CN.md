# 碳排放清单核对

输入单个组织和年度的活动清单及因子。每个活动使用独立 ID，电力只录一次，再关联不同口径的因子。所有因子由使用者提供并注明出处。

在本目录运行，使用 Python 3.12。只需要 Python 标准库。示例为合成数据。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe scripts/audit.py examples/synthetic.json --out reports/demo
.\.venv\Scripts\python.exe scripts/audit.py examples/review.json
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

合成样本按地点法为 720 kg CO₂e，市场法为 470 kg CO₂e。若把市场法电力排放又加进地点法，申报会变成 770，工具会标出差额。

第一条审计命令会写入 report.md 和 report.json。再次运行时请换新目录。第二条故意触发复核并返回 1。返回 0 表示指定范围内没有发现，2 表示输入或运行失败。请按[字段与算法](references/method.md)准备 UTF-8 JSON，保留原始记录和单位。报告中的数组下标从 0 开始。

**动手验证**。将燃料活动从 2 MWh 改成 7200 MJ，检查总量是否不变。结果只覆盖输入的活动，不能用于合规或碳中和认证。

把整个 `carbon-inventory-auditor` 文件夹放进项目的 `.agents/skills/`，开启新会话后可用 `$carbon-inventory-auditor` 指定本技能，附上本地路径和所用环境。不要把未脱敏的数据或报告发到公共仓库。[英文说明与 Linux 命令](README.md)
