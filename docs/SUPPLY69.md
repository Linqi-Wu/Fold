# 追问要保存的正文 / Confirm the exact text

## 中文

在 Windows 的智能模式中，不选附件，试试这段对话。

> 把上面那段话保存为“便签.txt”。

折页会先询问正文，并显示目标文件名。接下来在同一对话里回复

> 正文是“灯塔 007”。

检查审批卡。新文件名应为「便签.txt」，正文仅有「灯塔 007」，不包含外层引号或末尾句号。可拒绝。批准后仅新建一个文件，回读核对，遇到重名会停止。即使已关闭常规预览，仍须另行审批。

- 目标限单个新 TXT 或 Markdown 文件。引号内保留空格、制表符和换行，Windows 换行转为 LF。一次只发正文，避免嵌套引号。
- 询问只保留五分钟，限本次会话的下一条回复。可以回复「取消保存」。切换会话、重启或回复无效时，请重新发送带正文和文件名的完整请求。历史对话本身不会恢复待补正文的状态。
- 折页不会自行取用之前的答复或搜索工作区。两轮文字会进入本地对话历史。需要保密的内容请勿输入。此功能针对保存已给出的文字。若想导出刚完成的核对结果，请用[追问保存核对结果](SAVE67.md)。

## English

In Smart mode on Windows, leave attachments empty. Try these two turns in the same chat.

> Save the previous message as "Note.txt".

When Fold asks what to put in that file, reply within five minutes.

> The text is "Beacon 007".

Review the proposed name and exact body. Approve to create and read back one new file, or reject the preview. An occupied name stops creation. Approval is required even with routine preview switched off.

Only one new TXT or Markdown file is supported. Spaces, tabs and line breaks inside the quotes are kept, with CRLF converted to LF. Avoid nested quotes. Keep other actions separate.

Reply with “Cancel this save” to stop. Changing conversations, restarting or giving an invalid reply clears the pending destination. Start again with a [complete request](TEXT68.md). The two turns remain in local history. A saved conversation cannot authorize a write. Fold will not copy a prior answer or look through the workspace to guess the intended text.
