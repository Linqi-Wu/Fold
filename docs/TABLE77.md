# 把核对结果保存为 Markdown 表格

在 Windows 版的同一条消息中，手动选择 2 至 6 份 TXT 或 Markdown 原件，说明核对哪些字段，明确要求 Markdown 表格并给出一个新的 .md 文件名。例如，

> 请逐项核对两份附件的站号和车次是否一致，把核对结果整理成 Markdown 表格，保存为“核对表.md”。

预览会显示表头、原件顺序和文件名。检查后再批准。以下示例的站号相同，车次大小写不同。

| 文件 | 站号 | 车次 |
| --- | --- | --- |
| 西站.txt | 006 | Tx |
| 东站.md | 006 | tx |
| 结论 | 一致 | 不一致 |

在「来源」中，文件旁显示原文字段所在行与对应的报告行。报告的第 1 行是表头，第 2 行是分隔行，第 3 行起按所选顺序列出原值。末行给出每项结论。可在原对话中重新核验已生成的报告。

- 比较保留前导零、大小写和内部空格。遇到竖线、星号或尖括号等符号时，报告会使用字符引用，防止原值改变表格结构。在纯文本编辑器中可看到这些引用。
- 只指定 .md 文件名时，继续使用原来的逐行格式。明确要求表格却指定 .txt 时，请改用 .md。逐项核对表格需要在首次请求中明确提出。
- 只能新建一个文件。已有同名文件不会被覆盖。拒绝审批后不会创建报告。不要把发送或删除等其他动作合并进来。

# Save a comparison as a Markdown table

On Windows, attach two to six TXT or Markdown files. Request a field comparison, a Markdown table and one new .md filename in the same message.

> Compare Gate and Badge field by field in both files. Save as "Review.md" using a Markdown table.

Check the column headings, selected file order and target before approving. For example,

| File | Gate | Badge |
| --- | --- | --- |
| West.txt | 006 | Tx |
| East.md | 006 | tx |
| Result | Match | Mismatch |

Sources shows the original line numbers and the corresponding report line. Data starts on line 3. The last row compares each field using the literal values, including case, leading zeros and internal spaces. Character references protect cell boundaries and escape markup. You can verify the delivered file in the original conversation.

A .md filename alone keeps the previous line layout. Use .md and request a table explicitly in the initial instruction. Creating the file requires approval. Existing files are preserved. Sending, deleting or writing multiple files is outside this request.
