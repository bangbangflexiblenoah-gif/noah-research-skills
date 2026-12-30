# 预测区间与时间泄漏审计

用预测发出时已经发布的误差回放预测区间。每个记录必须给出带时差的发出时间、目标时间和真实值首次可用时间。按文本序列编号和预测步长分别统计。

在本目录运行，使用 Python 3.12。只需要 Python 标准库。示例为合成数据。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe scripts/audit.py examples/synthetic.json --out reports/demo
.\.venv\Scripts\python.exe scripts/audit.py examples/review.json
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

目标覆盖率 80% 时，第五条才首次得到半径 3 MW 的区间。换成 95% 后，窗口最多只有 12 个误差，低于最低要求 19 个，只能报告样本不足。

第一条审计命令会写入 report.md 和 report.json。再次运行时请换新目录。第二条故意触发复核并返回 1。返回 0 表示指定范围内没有发现，2 表示输入或运行失败。请按[字段与算法](references/method.md)准备 UTF-8 JSON，保留原始记录和单位。报告中的数组下标从 0 开始。

**动手验证**。把第一条 available 延到 05:00Z，再看第五条还能否生成区间。注意时间依赖会影响覆盖率保证，这个实验没有训练预测模型。

把整个 `forecast-uncertainty-auditor` 文件夹放进项目的 `.agents/skills/`，开启新会话后可用 `$forecast-uncertainty-auditor` 指定本技能，附上本地路径和所用环境。不要把未脱敏的数据或报告发到公共仓库。[英文说明与 Linux 命令](README.md)
