# 电池参数可辨识性审计

按放电电流为正、电压单位 V、时间单位秒准备样本，提供独立的荷电状态与开路电压曲线。只用前段拟合，末段电流驱动开环验证。

在本目录运行，使用 Python 3.12。先在独立环境安装 requirements.txt 中指定的 NumPy 与 SciPy。安装后可离线运行。示例为合成数据。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/audit.py examples/synthetic.json --out reports/demo
.\.venv\Scripts\python.exe scripts/audit.py examples/review.json
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

脉冲样本可恢复 R₀ 约 0.035 Ω、R₁ 约 0.05 Ω、时间常数约 15 秒，局部秩为 4。静置样本的误差为零，但秩仅为 1，程序不提供参数结论。

第一条审计命令会写入 report.md 和 report.json。再次运行时请换新目录。第二条故意触发复核并返回 1。返回 0 表示指定范围内没有发现，2 表示输入或运行失败。请按[字段与算法](references/method.md)准备 UTF-8 JSON，保留原始记录和单位。报告中的数组下标从 0 开始。

**动手验证**。给最后一个电压值增加 0.1 V。训练误差应保持很小，留出误差会增大。不要据此推断电池安全性或故障。

把整个 `battery-parameter-auditor` 文件夹放进项目的 `.agents/skills/`，开启新会话后可用 `$battery-parameter-auditor` 指定本技能，附上本地路径和所用环境。不要把未脱敏的数据或报告发到公共仓库。[英文说明与 Linux 命令](README.md)
