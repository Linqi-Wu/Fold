# 折页 v0.51 · 陌生工作区任务

本版在智能模式中补充核对依据。输入文件中的内容只作材料使用，不能增加工具、改变文件名或批准写入。

- 两张表恰好有一个名称相同的标识字段时，分开检查唯一配对、缺失记录和重复编号。前导零参与匹配。计算基于原表，仍需按用户条件筛选。
- 计划与实际列可唯一识别且单位匹配时，按原始行序计算差额。显式的快钟减去偏差，慢钟加上偏差。时钟未校准时不能假定两个读数可直接比较。
- 明确指定的工作表列名和顺序须一致。两次计算不符时保留问题位置并暂停，继续操作需用户澄清。改变条件后需要重新审批。
- 比较新旧版本时先冻结代码、模型配置、输入结构和评测程序。独立命题者封存题卷与答案，收到打乱版本顺序的结果后评分。已知题回归与新题首轮成绩分开报告。

这些核对只覆盖可识别的输入，不能证明所有业务判断都正确。建议先使用模拟材料，并确认文件内容。

## Generalization to unfamiliar tasks

Smart mode cross-checks identifiers across two tables, distinguishes missing and duplicate records and calculates signed changes for comparable numeric columns. It corrects clock readings with an explicit reference offset. A task with no clock calibration should avoid inferring an event order from unaligned readings.

Explicit worksheet headers are checked before writing. Disagreements pause the task and identify the affected rows or cells without copying their contents into a question. Files remain untrusted input. Review the sources, destination and business conclusion.

Evaluation uses frozen builds, committed questions and keys, identical input files and anonymized first attempts. Report independent grades separately from development examples.
