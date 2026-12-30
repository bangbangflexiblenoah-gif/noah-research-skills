# 三个离线科研检查工具

从 [v0.1.0 发布页](https://github.com/bangbangflexiblenoah-gif/noah-research-skills/releases/tag/v0.1.0) 下载所需 ZIP 和 SHA256SUMS.txt，按[英文首页](README.md)核对哈希后解压到目标项目的 .agents/skills/。每个目录内应直接看到 SKILL.md。重新打开项目即可按名称调用。无需模型也可以运行 Python。

- [调度审计](skills/energy-model-auditor/README.zh-CN.md) 检查功率守恒、期末电量、时间轴和容量。缺少效率时明示未查。
- [电表检查](skills/uk-meter-audit/README.zh-CN.md) 保留文本编号，按伦敦当地日期检查缺失、重复、冲突和连续全零日。
- [证据核查](skills/research-evidence-checker/README.zh-CN.md) 把摘录和给定原文对照，保留位置。即使命中，也要人工核实论点。

下载源码后，在仓库根目录用已激活的 Python 3.12 环境运行

```sh
python -m pip install -r skills/uk-meter-audit/requirements.txt
python tools/test.py
```

每项的中文说明里都有单独运行命令和可改动的例子。返回 0 代表指定范围内未发现问题，1 代表有核查项，2 代表运行失败。不要公开包含电表编号或论文原文的报告。Windows 11 已实测，Linux 未实测。
