# Smart mode · 智能分流与来源确认

Windows v0.61

普通提问和对粘贴正文的改写可以直接在对话中完成。问题里出现和文件名相同的词，不会因此选中该文件。

- 如果问「这份报告说了什么」而工作区有多份候选，先点选需要的原件。折页会保留当前草稿，核对问题和来源后再发送。没有自动重发。
- 要追问上次用过的材料，请在同一对话中选用上轮来源。若要求排除部分文件或事先同意读取，请核对列表并明确可读取的范围。
- 指定文件名时，建议使用双引号或「」并写全扩展名，尤其是文件名含空格时。Smart 模式支持部分直接英文文件名。新建的目标名和原件名分开检查。
- 明确要求处理整个工作区时，仍有格式、数量和安全限制。已有的「根据材料」等本地任务可能选用多份工作区材料。限定范围时，请通过附件选择 1 至 6 份文件。

这些判断依赖文字规则。它们无法覆盖所有指代、否定与复合指令。执行前仍应核对来源和计划。以上变动不改变模型、云端权限或写入审批要求。

## English

In Smart mode, general questions and edits to pasted text can stay in chat. Partial matches with filenames do not select a document. When a reference is ambiguous, choose the intended files, review the draft and send it yourself. For follow-ups you can reuse the previous sources in the same conversation.

Quote exact names including their extension, especially names with spaces. Choose one to six files explicitly to narrow the scope. Existing local requests about workspace materials may still involve multiple documents. The same file checks and approval rules apply. The router uses language patterns and can misinterpret complex instructions.

## Verification

Run the public request and binding tests with grid54. On Windows use test_execution61 for the isolated controller and conversation archive. Mock chat replies and headless interaction tests cannot measure live model quality or native window behavior.
