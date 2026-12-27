# 多文件逐列摘录 · Multi-file extraction

## 按字段摘录

在本地智能模式中，一份文件也可以只取一个字段。例如“读取甲.txt，提取值班员，只回答原值。”如果希望存成文件，请指定新文件名，例如“读取甲.txt，提取值班员，写入名单.txt，只写原值。”只支持每行一项、用冒号分隔字段名与值的纯文本或简单 Markdown 记录。

多份原件应列明文件顺序、每份一行和多列的分隔符。例如“来源：甲.txt，乙.txt。按来源顺序提取岗位和值班员，每份一行，用竖线分隔，写入安排.txt。”若你只允许读取其中一份，请先单独选择该文件。预览后再批准新建。

## 指定每行格式

在本地智能模式中，选择 2 至 6 份 UTF-8 纯文本或简单 Markdown 原件。每个文件代表一条记录，每行只写一项字段与值。明确列出文件名和列的顺序。

> 根据「甲.txt」、「乙.txt」，新建「交接.txt」。按文件提及顺序，每个文件一行，每行格式为「岗位｜值班员｜班次」，只写原值，不加标题。

例如，第一份材料可以这样写。

```text
岗位：北门
班次：晚班
值班员：周宁
```

第一行会写成 `北门｜周宁｜晚班`。同名、同值或带前导零的编号会保留。原文件不会修改。只需在聊天中查看时，可将新建要求改为“直接回复”。

1. 在预览中检查文件范围。写入仅允许在批准后新建一个文件。
2. 若某一列有多个值，折页会列出候选行号。可回复“第2份第2列取第5行”。这表示按提及顺序第 2 份原件、输出格式第 2 列、原件第 5 行。只有当前待确认的候选行可被选择。回复会使原批准失效，写入前须重新批准。最多补充三轮。
3. 若缺少字段，请补齐原件后另起任务。若原件已变化，折页会停止旧任务。不能在补充框里输入替换值或改文件范围。
4. 完成后可从“来源”查看每一列在当时文件中的行号。空行也计入行号。历史记录显示执行时的快照，查看不会重新读取现有文件。

### 范围

清楚指定的原文摘录由本机直接完成，无需启动模型推理。复杂改写、跨行字段、多条记录、公式和任意表格转换不属于这个提取工具。未能识别的任务可能进入原有的规划流程，或要求重述。来源行号不能证明原文件里的事实本身正确。

## English

Chinese field extraction requests can also name a single TXT or Markdown record. For example, “读取甲.txt，提取值班员，只回答原值。” returns just the value of 值班员 in chat. When requesting a saved copy, name a new file and approve the preview. With several inputs, specify their order, one row per file and a separator between fields. Select just the files you authorize Fold to read.

In local Smart mode, name two to six UTF-8 text files, each containing one record with a single label and value per line. Use a colon between them. A simple example is `Name: Ivy` followed on the next line by `Shift: PM`.

> Using "North.txt" and "East.txt", create "Roster.txt". In the order listed, one row per file, format "Name|Shift", no header.

Review the selected files and approve creation. Values are copied from the specified physical lines, preserving leading zeros and repeated rows. For a conflict, select one of the listed source lines using the displayed format. For example, `File 2 column 2 line 5` selects line 5 for column 2 in the second file. Review and approve the revised request again. Missing values require a corrected source and a new request.

The Sources view shows the original line numbers for completed extractions. It uses the recorded snapshot. It does not reopen the current files. Unsupported requests can take the existing reasoning route or require clarification. This feature verifies extraction fidelity within its supported format. It cannot establish whether a source statement is true.
