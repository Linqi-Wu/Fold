# 沿用上轮来源 · Read-only follow-ups

## Windows 智能模式

1. 在本地工作区选取 2 至 6 份 [UTF-8 单条文本记录](LOOKUP58.md)。例如先选“西门.txt”，再选“东门.md”。每份原件有站点、负责人、编号三个字段。
2. 问“每个站点的负责人是谁？”。任务核对成功后，在同一段对话里点击“沿用上轮 2 份来源”。
3. 检查文件及顺序。可以移除多余的文件，至少保留两份。提问“刚才那几份里的编号呢？”。

如果原件中两条编号分别是 0074 和 0028，折页会按选择顺序给出以下结果。

    西门.txt｜0074
    东门.md｜0028

进入这次任务的“来源”，可以核对每个编号对应的原文和行号。上一轮的“来源”保留当时的快照。再次提问会检查选中原件的内容是否变化。文件变更或找不到时请取消沿用，手动选取当前原件，重新发起完整任务。

- 仅最近一轮通过核验、由明确选取的来源生成的只读提取任务会提供此入口。切换对话、临时对话、暂停记忆或单次引用时不能借用另一段对话的来源。重新打开原会话仍需主动选用。
- 沿用时只能逐份查证。单字段使用“文件名｜值”，多字段沿用[原有规则](LOOKUP58.md)。不能添加或替换文件、改变顺序、写文件或代发信息。无法确定字段时会要求澄清。
- 候选值冲突时，按提示选择本次原文行号。上轮的选择不自动套用。未查询的字段有重复也可能意味着一份文件里存在多条记录，此时会提前停止。请先整理出明确的单条记录。
- 此功能需要本地智能模式。只使用已核验任务的来源清单和本轮读取的原件，不把旧回答当作依据，不向外部模型发送原文。未选择来源的普通聊天仍不能保证事实准确。

## Windows Smart mode

Select two to six [single-record text files](LOOKUP58.md). With a Station, Lead and ID on separate lines in each file, ask “Who is the lead for each station?” Once the read-only result is verified, choose **Reuse previous sources** in the same conversation, review the order and ask “What about the ID?” A single field returns one line per file, such as `West.txt｜0074`. Check **Sources** for each physical line. Multi-field questions retain the [existing format](LOOKUP58.md).

You can remove files, leaving at least two. To add, replace or reorder files, cancel reuse and start a new task. The previous evidence is a snapshot. Fold checks the selected originals again before answering. Changed or missing inputs stop reuse. A conflicting value requires a new choice, even after the same question was resolved earlier. Repeated labels outside the requested fields can indicate multiple records and stop the first task.

Reuse requires explicit selection and the most recent verified read-only task in the current workspace and conversation. It grants no permission to write, send, open extra sources or borrow an answer. Temporary chats, paused memory and one-time references are excluded. These checks run locally without sending source text to an external model.
