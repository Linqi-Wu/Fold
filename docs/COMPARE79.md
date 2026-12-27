# 核对两段原文 · Compare two texts

Windows 用户不必先下载模型或把原文做成文件。初次配置时选择「免模型试用」→「核对两段原文」。已经在用折页时，可在「模型与资源」里打开同一个工具。

## 只核对你点名的字段

在空白窗口点击「填入示例」，或自己粘贴两条记录。试试这样问。

> 请逐项核对两段文字的站号和车次是否一致。

原文 A

```text
站号：007
车次：K18
```

原文 B

```text
车次：K18
站号：7
```

选择「开始核对」或按 Ctrl + Enter。结果按提问顺序展示。

| 字段 | 原文 A | 原文 B | 结论 |
| --- | --- | --- | --- |
| 站号 | 007（第 1 行） | 7（第 2 行） | 不一致 |
| 车次 | K18（第 2 行） | K18（第 1 行） | 一致 |

每边一条记录，每行一个字段和原值，用中文或英文冒号分隔。每段最多 1,000 个字符，问题最多 240 个字符。可明确核对 1 至 6 个字段。空行计入行号，忽略值两端空白，保留大小写、内部空格和前导零。缺项、重名、隐藏字符或记录含混时，请修正原文后重新核对。修改输入会清掉旧结果。

这个工具不读取文件或自动获取剪贴板内容，不调用模型，也不会把内容写进任务记录或对话。关闭窗口会清空表单。请勿粘贴口令或敏感信息。需要保存报告时，另在智能模式下选择原件并按[文件核对说明](NAMING78.md)操作。

## English

During setup choose **Try without models → Compare two texts**. Once configured, open **Models & resources → Compare two texts**. Fill the empty form with the example or paste one record per side. Ask “Does Gate match in both texts?” or “Compare Gate and Badge field by field in both texts.”

| Field | Text A | Text B | Result |
| --- | --- | --- | --- |
| Gate | 007 (line 1) | 7 (line 2) | Mismatch |
| Badge | K18 (line 2) | K18 (line 1) | Match |

Use one field and value per line, separated by a colon. Ask about one to six fields. Keep each record within 1,000 characters and the question within 240. Choose **Compare** or press **Ctrl + Enter**. Values retain leading zeros, capitalization and inner spaces. Outer spaces are trimmed. Blank lines count when locating the source. For missing or repeated fields, hidden characters or unclear records, edit the inputs and compare again.

The form does not read files, fetch the clipboard, call a model or save your text in chat or task history. Closing clears the form. Keep credentials and sensitive material out of the example. To save a report from selected files, use [Smart mode](NAMING78.md) separately.
