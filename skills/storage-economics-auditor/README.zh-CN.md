# 储能经济性审计

把同一项目的年度充放电量与收益表放在一起核对。先确认容量是交流侧可交付电量、价格按每 MWh 计、折现率为小数。输出按年份列出异常。

在本目录运行，使用 Python 3.12。只需要 Python 标准库。示例为合成数据。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe scripts/audit.py examples/synthetic.json --out reports/demo
.\.venv\Scripts\python.exe scripts/audit.py examples/review.json
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

初投 100、两年各净流入 60，按 10% 折现得到净现值约 4.13。把第二年放电量改为 3 MWh 后，估值应暂停。

第一条审计命令会写入 report.md 和 report.json。再次运行时请换新目录。第二条故意触发复核并返回 1。返回 0 表示指定范围内没有发现，2 表示输入或运行失败。请按[字段与算法](references/method.md)准备 UTF-8 JSON，保留原始记录和单位。报告中的数组下标从 0 开始。

**动手验证**。把两年 other_cash 设为 170 与 −192，net_cash 改为 230 与 −132。解释为什么 10% 和 20% 都能使净现值为零。程序不负责投资判断。

把整个 `storage-economics-auditor` 文件夹放进项目的 `.agents/skills/`，开启新会话后可用 `$storage-economics-auditor` 指定本技能，附上本地路径和所用环境。不要把未脱敏的数据或报告发到公共仓库。[英文说明与 Linux 命令](README.md)
