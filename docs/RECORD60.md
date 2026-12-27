# 重复字段与单条记录确认 · Single-record review

## 什么时候需要我确认？

在 Windows 本地智能模式中，选取两份[单条文本记录](LOOKUP58.md)，询问“每个站点的负责人是谁？”。如果其中一份文件同时出现两个编号，例如下面这份记录，折页会暂停。

    站点：芦原
    编号：0022
    负责人：严羽
    编号：0039

**先核对原件。** 如果这些行确实属于同一条记录，点击“核对单条记录”，查看文件名、重复字段和两个行号。勾选确认后提交，再手动执行计划。若无法判断，或文件含多个站点，请取消，在整理清楚后重新选择来源。

本次只交付所问的站点和负责人。编号没有被选用，也不会写入文件。“来源”显示已采用的原文行和未用于答案的重复字段。之后若[沿用来源](FOLLOWUP59.md)问“编号呢？”，要重新选择原文行。确认文件只有一条记录，无法确定哪个编号正确。

以下情形不能用这个确认继续。

- 所问的字段有重复。请按本次提示选用原文行。
- 多个文件或字段有冲突，同一未问标签超过两次，拼写不一致，所需字段缺失，或原文不可信。
- 改变文件或操作范围，或原件已变更。重新确认前请先核对现状。
- 显式输出模板、创建文件和需要审批的操作。本功能只适用于逐份查证原文的只读问题。

## English

Suppose you ask “Who is the lead for each station?” in local Smart mode. A file lists two IDs and only one station and lead. Fold pauses and shows the file, the repeated field and the physical line numbers.

Check the original. Use **Review single record** only if all its fields describe one record. Check the box, confirm, then manually resume the task. If unsure, cancel. The result includes only the requested fields. **Sources** keeps the unused field separate from the cited lines. No ID is chosen and no file write is authorized.

Asking for the ID later requires a new line selection. Missing fields, several conflicts, look-alike labels, modified inputs and unsafe text cannot be cleared through this confirmation. This path is limited to read-only lookups and does not apply to explicit output templates or writes.
