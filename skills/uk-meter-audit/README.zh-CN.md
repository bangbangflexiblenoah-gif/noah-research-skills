# UK Meter Audit 中文上手

每行是一段半小时电量，单位 kWh。时间戳表示开始时刻，优先用 UTC。无偏移时先确认来源时区，再加 --naive-zone Europe/London 或 --naive-zone UTC。示例为 2025 年 3 月 30 日，46 条刚好完整。复制后删掉一条，缺失比例应为 1/46。连续零值只能提示核查，不能推断用户行为。

解压后进入含 SKILL.md 的目录。安装为技能时，把整个 uk-meter-audit 文件夹放进项目的 `.agents/skills/`。在已激活的 Python 3.12 环境下，Windows PowerShell 和 Linux 终端都可以执行

```sh
python -m pip install -r requirements.txt
python scripts/audit.py examples/synthetic.csv --out reports/demo
python -m unittest discover -v -s tests
```

打开 reports/demo/report.md 看摘要，在 report.json 复核完整记录。再跑时换一个新目录，或去掉 --out 和目录名直接看 JSON。返回码 0 表示检查范围内未发现问题，1 表示有待核查项，2 表示输入格式或运行错误。只在 Windows 实测过。详见[算法和限制](references/method.md)。
