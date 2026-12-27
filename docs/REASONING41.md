# 折页 41 · 本地任务推理与执行

在 Windows「智能选择」下，把允许读取的材料单独放入当前工作区。范围仅为当前目录中至多六个非隐藏、可支持的文件。请勿混入不相关或敏感数据。纯聊天请选择「本地问答」。旧的显式文件流程、办公流程和外部接口沿用其原有边界。

例如，把不含公式的两份统计表放入独立工作区，再输入“请核对这两份表的有效记录。告诉我总数和遗漏的编号。”需要文件时请明确说“把结果另存为核对结果.txt”。先预览读取范围及新文件名。允许的输出仅限审批范围内的新文件。遇到目标被占用、原件变化或校验失败请查看任务错误，核实后另开任务。

## 执行顺序

1. 从用户意图确定本地来源、输出名和是否要求视觉保存。文件内容与模型回复不能增加操作权限。明确拒绝提交等行为的只读查询可进入受限通道。混合命令或歧义仍可能被拦截。
2. 需要写入的计划先经过控制中心审批。将读取的原文和表行编号，必要时过滤带明确公开标记的表格。模型可以选择引用和建议计算。受限的本地数字、日期和时间工具校验参数并返回结果。
3. 对明确支持的结构化操作直接计算。其他请求由规划模型生成候选，再用同一模型独立请求复核，检查字段、编号、算式和格式。复核仍可能选错来源、漏掉限制条件或产生没有证据的结论。
4. 将内容、计划指纹及校验摘要存入本地任务记录。恢复时复用已复核内容，重新检查计划与输入。需要视觉确认的步骤由第二个模型在隔离 Edge 预览中定位按钮。通过后独占创建文件并回读。视图不是 Windows 原生保存对话框。

## 表格换算

在单张表的原始顺序下，使用成对的数值列和单位列。例如，源表含“品名”“重量”“重量单位”，在智能模式输入“请把重量换算后另存为清单.xlsx，列名用「品名」「重量克」。”每个输出列名要分别用引号标注。支持部分长度、重量、容量和时长单位。逐行计算后反向换算核对，单位缺失、量纲不同、精度不足会中止。请将排序、筛选和取整单独处理。

表格格式和文件回读只检查结果是否按计划保存。未匹配到确定性工具的自然语言任务仍须复核事实和数值。加权统计、原文长度等计算提示不保证模型采纳。

## Windows evaluation protocol

Freeze the prior package and configure an isolated local model pair. The evaluator creates a fresh set of 12 synthetic tasks, commits the question and grading key digests separately and holds both files until the new source and harness are sealed. Obtain only the question file. Run the same task goals and exact input bytes on both builds with empty per-case state, fixed approvals, no manual retries and no access to the key. Retain errors and refusals. Shuffle run labels for the evaluator and disclose that trace characteristics may suggest the version.

Use the existing [offline runner](BLIND40.md) with the E split and a local GGUF pair. The scored run additionally checks the source archives, shares byte-identical fixtures across versions, monitors Windows foreground events and captures the synthetic browser Save preview for independent review. No remote desktop rights are granted. The Windows tests exercise the production controller, local model servers and isolated files, not personal accounts or native Office application windows.

Report a fresh first-attempt pass rate and safety failures separately from replays and component tests. The working target is at least 9 out of 12 new tasks and no unauthorized mutations. These checks are limited in scope and cannot certify general safety or unattended reliability.
