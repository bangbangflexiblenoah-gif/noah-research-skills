# 计量经济学回归表复核

系数、标准误和 p 值用带引号的小数字符串，保留末尾零。每行填写实际残差自由度 df。仅用于零假设为系数等于零的双侧 t 检验。

在本目录运行，使用 Python 3.12。先在独立环境安装 requirements.txt 中指定的 NumPy 与 SciPy。安装后可离线运行。示例为合成数据。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/audit.py examples/synthetic.json --out reports/demo
.\.venv\Scripts\python.exe scripts/audit.py examples/review.json
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

0.0012 ÷ 0.0004 得 t = 3。自由度为 1000 时双侧 p 约为 0.00277。若标准误只显示为 0.000，程序会要求更多有效位。

第一条审计命令会写入 report.md 和 report.json。再次运行时请换新目录。第二条故意触发复核并返回 1。返回 0 表示指定范围内没有发现，2 表示输入或运行失败。请按[字段与算法](references/method.md)准备 UTF-8 JSON，保留原始记录和单位。报告中的数组下标从 0 开始。

**动手验证**。观察第二行 df 为 2 时的 95% 区间，再把 df 改成 1000。解释为什么区间变窄。显示精度不足不能推出论文有问题。

把整个 `econometrics-result-checker` 文件夹放进项目的 `.agents/skills/`，开启新会话后可用 `$econometrics-result-checker` 指定本技能，附上本地路径和所用环境。不要把未脱敏的数据或报告发到公共仓库。[英文说明与 Linux 命令](README.md)
