# Research Evidence Checker 中文上手

输入本地 JSON 数组，每条保留论点、标题、网址、原文、摘录和出处。示例的原文说没有降低峰值，论点却说降低了。脚本返回 0 仅表示结构与摘录检查通过。把摘录改成原文不存在的句子，观察 absent。人工仍须检查否定词、数值、条件及原始来源。报告含原文，请留在本地。

解压后进入含 SKILL.md 的目录。安装为技能时，把整个 research-evidence-checker 文件夹放进项目的 `.agents/skills/`。在已激活的 Python 3.12 环境下，Windows PowerShell 和 Linux 终端都可以执行

```sh
python scripts/audit.py examples/synthetic.json --out reports/demo
python -m unittest discover -v -s tests
```

打开 reports/demo/report.md 看摘要，在 report.json 复核完整记录。再跑时换一个新目录，或去掉 --out 和目录名直接看 JSON。返回码 0 表示检查范围内未发现问题，1 表示有待核查项，2 表示输入格式或运行错误。只在 Windows 实测过。详见[算法和限制](references/method.md)。
