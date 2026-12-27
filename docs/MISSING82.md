# 先给原文，再补文件名 · Supply a missing filename

在独立版首次设置时，选择「用自己的原文新建文件」。已完成双模型配置后也可以在智能对话中使用。请用虚构的文字测试。这个功能会把请求和结果记入本机对话与任务历史。

1. 发送「请新建一个文本文件，内容为“车次 K007”。」
2. 折页会问文件名。五分钟内在同一对话回复「新文件名是“行程.txt”。」
3. 检查预览中的文件名与全文。批准后才会新建文件，内容应为「车次 K007」。拒绝审批会保留工作区原样。

若第一步改为「新建一个 Markdown 文件，内容是“# 进度”。」，第二步请用 .md 文件名。格式必须与第一步一致。请使用工作区内尚未占用的普通文件名，省略目录。不要附加来源文件、代码或其他指令。已存在的文件不会被覆盖。

只补文件名时，请使用「新文件名是」开头。取消时回复「取消保存」。切换会话、超时、重启或回复无效后，需要重新说明原文和文件名。若一开始已有文件名，直接说「新建“行程.txt”，内容为“车次 K007”。」即可。[原文新建](LOCAL70.md)提供了完整示例。

## English

Choose **Create a file from your text** during setup, or use smart chat after setup. Try this with synthetic data. Requests and results stay in local conversation and task history.

1. Send **Create a text file containing "Cabin 007".**
2. When Fold asks, reply in the same conversation within five minutes with **New filename: "Cabin.txt".**
3. Check the name and full text. Approve to create the file with exactly **Cabin 007** as its contents. Reject to leave the workspace unchanged.

For Markdown, try **Create a Markdown file with the text "# Next stop".** and choose a new .md filename. Use just the filename, with the same extension as the requested format. Avoid attachments and additional actions. To cancel before preview, reply **Cancel this save.** After changing conversations, timing out, restarting or providing an invalid reply, submit the full request again. Existing files are never replaced.
