# 折页 v0.50 · Windows 文件交付与表格复算

在「智能」模式中指定本地工作区和新文件名。例如，“根据「种植.xlsx」新建「农产.xlsx」，做成长表，非零数量按从左到右三列「乡镇」「品种」「数量」。”原表首列为乡镇，其余列为各品种的数量。先核对来源和新文件名，再批准。目标已存在时请选择新名字。

- 明确的字段筛选只影响内容。“如果批准才新建”等条件尚未满足时，请另行确认。涉及重命名的提案只允许在明确保留原件的情况下新建核对稿。
- 对可识别的完整材料，本机可以按行展开非零矩阵、合并容量扣除占用和锁定、按组统计全部必修项目达标的不同编号、核算计费重量、计算首次人工回应时长。还可核算连续编号、交集上下界和通过率缺口。
- 表头、规则和来源范围需要匹配。首响时间使用月日、时分，同分钟不算发出之后。跨年、闰日或口径不清时请补充材料。未识别的规则可能进入模型复核。不要把旧题上的进步外推到所有业务。
- 完成前会检查创建记录、文件存在性与内容摘要。智能工作区还会重新打开成品，对照核定正文或逐格检查工作表。业务含义和原始材料的真实性仍需人工确认。
- 使用 Windows 11 ARM64 时需要 x64 应用兼容支持。离线安装包不含模型权重，首次下载模型需要联网。

## File delivery and table calculations

Use Smart mode with a local workspace. Check the proposed sources and the new filename before approval. Existing files are protected. A content filter applies to rows or fields. A condition on whether to create a file needs separate confirmation.

Supported tables use local calculations for nonzero rows, capacity, distinct eligibility, chargeable weight and first human response times. Headers and rule cards must match. Unrecognized structures may use model review. Unsupported or ambiguous cases may require clarification.

Fold checks creation records, the file and its digest before completion. For Smart workspace results it reopens the document or checks each cell against the reviewed draft. Review business conclusions yourself. Windows 11 on ARM64 requires x64 app support. Installers omit model weights.
