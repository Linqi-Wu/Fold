# v0.53 · 工作表计算与核验 / Workbook checks

## 使用范围

在智能模式中指定来源和一个新文件，例如「根据「记录.xlsx」按场馆分组，仅保留开放场次。人数乘时长后求和，按累计人时降序。新建「统计.xlsx」，列名用「场馆」「累计人时」。」在审批页核对文件、输出和条件。原件不会被替换。

工作区只使用本地推理。现有精确计算优先。上下文至少 8192、来源完整且每本一张表时，规划模型可提议只读计算步骤。筛选、唯一右键关联、按键保留首条、分组、去重计数、算术、四舍五入和排序由程序完成。数字文本按需转换，编号保留前导零。视觉模型的职责与权限不变。

第二次规划只看原始任务与材料。两套计划分别执行，逐项核对表头、行序、数值及类型。只允许一次结构纠错。右键不唯一、计划冲突和依据不足会暂停。写入前重新验证审批与输入，重放两份计划并核对生成文件。两次同源推理仍可能误解同一业务规则，请核对单位、例外和未匹配项。

每表 2 至 100 行（含标题），至多 24 列。已有工作区材料总量、敏感数据和交付限制仍有效。没有匹配行时暂停。未进入此路径的任务沿用原有核验流程，例如小上下文、脱敏、非结构化材料和需要此计算语言以外能力的任务。模型没有执行任意代码、外部公式和改写文件路径的权限。

## 关联两个工作簿

明确指定两份来源和各自的关联键。例如「按「材料.xlsx」的代码关联「规格.xlsx」的编号，按组别汇总已领乘单位克数，按合计克数降序，新建「分布.xlsx」，列名用「组别」「合计克数」。」审批时请核对两份来源和唯一的新建文件。右表同一个编号出现多次会暂停。

## 云端复测

在解压后的源码目录或精简复测包中运行以下命令。只需 Python 3.12 标准库。使用无网络、无凭据的临时环境。首行测试日志及结尾 JSON 可用于定位失败与核对模块摘要。

```text
python -I -S -B -X utf8 scripts/cloud53.py
```

本命令只跑公开的合成算例。Windows 离线工作流回归使用 scripts/test.py，需安装锁定依赖。真实任务盲测须另备 Windows 双模型环境、独立封存的任务和首次作答证据。三类结果分别统计。独立评测方只接收冻结的计算模块，无需用户文件、凭据或模型权重。

## English

In Smart mode, specify the inputs and one new workbook, then check the scope before approving. For eligible local tasks with at least 8192 tokens of context, the planner proposes two calculations in separate requests. Each uses the original material. A bounded interpreter handles a unique-key join, filtering, first-row deduplication, grouping, arithmetic, rounding and sorting. The existing exact operations take priority. Existing checks cover other tasks.

Each input workbook must have one complete sheet with 2–100 rows including headers and up to 24 columns. Existing evidence limits apply. There is one structural retry. Conflicts, empty matches and ambiguous right keys stop delivery. Before writing, Fold replays both calculations and checks the actual workbook. Matching interpretations may share a mistake. Review units and business exceptions.

The command above runs synthetic checks in an isolated standard-library Python 3.12 process. Use a disposable offline host with no credentials. Record the JSON result and file hashes. Report portable calculations, Windows integration tests and independent dual-model trials separately.
