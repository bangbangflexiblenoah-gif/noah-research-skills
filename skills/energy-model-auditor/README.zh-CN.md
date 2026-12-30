# Energy Model Auditor 中文上手

给单节点调度表查错。功率用 MW，期末储能用 MWh。时间戳是时段起点，必须含 UTC 偏移。示例从 1 MWh 开始，半小时充入 2 × 0.9 × 0.5 = 0.9 MWh，下一段扣掉 0.8 ÷ 0.8 × 0.5 = 0.5 MWh。复制示例，把首行发电量 5 改为 6，观察 1 MW 的失衡。没有供需列时仅可明确选择 --storage-only，不能据此声称全网可行或盈利。

解压后进入含 SKILL.md 的目录。安装为技能时，把整个 energy-model-auditor 文件夹放进项目的 `.agents/skills/`。在已激活的 Python 3.12 环境下，Windows PowerShell 和 Linux 终端都可以执行

```sh
python scripts/audit.py examples/synthetic.csv --minutes 30 --initial 1 --capacity 2 --eta-charge 0.9 --eta-discharge 0.8 --out reports/demo
python -m unittest discover -v -s tests
```

打开 reports/demo/report.md 看摘要，在 report.json 复核完整记录。再跑时换一个新目录，或去掉 --out 和目录名直接看 JSON。返回码 0 表示检查范围内未发现问题，1 表示有待核查项，2 表示输入格式或运行错误。只在 Windows 实测过。详见[算法和限制](references/method.md)。
