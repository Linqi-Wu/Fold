# v0.55 · 任务理解与交付核验 / Task and delivery verification

## 工作区任务

在智能模式中指定来源、交付目标与必要条件。审批页会列出可核验的要求。模型不会因为文件内容、修订建议或工具输出而取得额外权限。

- 文本可指定行数、字数、必含或排除的词句。例如“根据「入场.txt」，新建「通行.md」。只写一行，每行格式为「入口｜编号」。正文必须包含「东站」。” 来源每行是唯一字段和值时，可核对明确的单行字段顺序及对应值。
- 表格可检查列顺序、数据行数、唯一键及多列排序。单个完整工作表且全部子句能明确解释时，可直接按列名筛选、去重、计算、分组、汇总和排序。示例“根据「交接.xlsx」，筛选「件数」大于等于2的行，按「库区」分组，求「件数」合计为「总件数」，统计行数为「笔数」，输出列为「库区」「总件数」「笔数」，按「总件数」降序，生成「清点.xlsx」。”
- 无法完整匹配的表格任务沿用原核验流程。涉及例外规则、未明确的单位或未解决的歧义时，请核对结果或补充条件。系统只能检查已明确识别的条件，不能保证理解所有自然语言。
- 文本复核后若仅有可修正的格式或明确内容偏差，可以从原始资料重新起草一次。仍未达标会暂停。来源改变、审批失效、未核实的编号或待澄清的业务判断不能借此放行。不会反复发送或写入。表格原有的计划重建与独立计算机制继续保留。
- 生成文件前核对目标、原始证据和审批。写入后重新读取文件，并在任务完成前核对内容、文件指纹与交付要求。遇到并发修改会保留现场。用户补充导致任务变化时按原有流程重新申请审批。

## 复测

[分布式复测说明](GRID54.md) 中的任务清单由本版生成时，会纳入公开的理解、工具选择、计算及修正测试。使用当前源码包和新任务编号。整批移到云端可省略 --reserve 参数。在本地只合并回执时，无需执行工作节点。Windows 控制器与真实文件回归保留独立报告。所有合成检查都不能代替实际双模型评测。

## English

Smart workspace tasks can display explicit length, phrase, field, column, row, uniqueness and ordering requirements before approval. An exact single-sheet request may run through a bounded calculator. Unsupported clauses return to the existing review path.

A text draft with a verifiable content or format mismatch may be recomposed once using the original evidence. A failed revision pauses the workflow. This does not extend approval, retry an external action or override missing evidence. Verification runs again before a new file is written and after its contents have been read back. Review business assumptions and any requirements the task plan could not recognize.

The portable suite covers synthetic instructions, calculations and recovery. Use [distributed checks](GRID54.md) with a new job ID. Omit --reserve to run the entire portable job on the remote pool. Windows integration and live model evaluations are separate.
