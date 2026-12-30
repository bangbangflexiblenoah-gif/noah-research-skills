# Noah Research Skills · 九个可独立运行的科研工具

从 [v0.2.0](https://github.com/bangbangflexiblenoah-gif/noah-research-skills/releases/tag/v0.2.0) 选一个工具下载，同页的 SHA256SUMS.txt 用于核对文件。九个 ZIP 分别包含测试、说明、来源和许可证。三个原有工具的命令行仍显示 v0.1.0。

| 中文指南 | 适用问题 |
| --- | --- |
| [储能经济性审计](skills/storage-economics-auditor/README.zh-CN.md) | 把同一项目的年度充放电量与收益表放在一起核对 |
| [预测区间与时间泄漏审计](skills/forecast-uncertainty-auditor/README.zh-CN.md) | 用预测发出时已经发布的误差回放预测区间 |
| [科学单位与量纲审计](skills/scientific-units-auditor/README.zh-CN.md) | 把单位、数值和目标单位填进 checks |
| [电池参数可辨识性审计](skills/battery-parameter-auditor/README.zh-CN.md) | 按放电电流为正、电压单位 V、时间单位秒准备样本，提供独立的荷电状态与开路电压曲线 |
| [计量经济学回归表复核](skills/econometrics-result-checker/README.zh-CN.md) | 系数、标准误和 p 值用带引号的小数字符串，保留末尾零 |
| [碳排放清单核对](skills/carbon-inventory-auditor/README.zh-CN.md) | 输入单个组织和年度的活动清单及因子 |
| [单节点调度审计](skills/energy-model-auditor/README.zh-CN.md) | 按时段复核功率守恒、期末电量和时间轴 |
| [英国半小时电表](skills/uk-meter-audit/README.zh-CN.md) | 区分伦敦夏令时、缺失、重复和全零日 |
| [证据核查](skills/research-evidence-checker/README.zh-CN.md) | 对照摘录和原文，保留需人工判断的语义问题 |

## 最快上手

解压一个 ZIP 到目标项目的 `.agents/skills/`，或从仓库复制一个完整的技能目录进去。不要覆盖已有安装。重新打开项目可用 `$storage-economics-auditor` 等名称指定工具。直接运行 Python 不需要智能体。

在储能经济性工具的目录运行以下命令。正常例子写入新目录。第二份样本故意把第二年的放电量改错，应返回 1，暂停估值。

```powershell
py -3.12 scripts/audit.py examples/synthetic.json --out reports/demo
py -3.12 scripts/audit.py examples/review.json
```

单独安装电池拟合或计量工具时，在 Python 3.12 独立环境执行 `python -m pip install -r requirements.txt`。六个新工具均读 UTF-8 JSON。另四个新工具只用标准库。原版电表检查用 tzdata。

## 整库复测

在仓库根目录和已激活的 Python 3.12 虚拟环境执行

```sh
python -m pip install -r requirements.txt
python tools/test.py
python tools/build.py dist
python tools/verify_dist.py dist
```

压缩包包含同名父目录。构建程序不覆盖已有 dist。运行前按[英文说明](README.md)核对校验和。历史三个 ZIP 保持原始版本号。状态 0 表示在所列范围没有发现，1 表示需核查，2 表示运行失败。报告中的输入摘要、标识符和原文可能敏感，未经授权请勿外传。测试使用 Windows 11 合成样本，未实测 Linux、自动路由成功率或实际用户成效。
