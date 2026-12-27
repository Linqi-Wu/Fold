# 用日常问法核对原件 · Read-only lookups

选择 2 至 6 份各含单条记录的 UTF-8 文本或简单 Markdown 文件，使用本地智能模式。这类只读任务可以直接提问，不用写模板或指定文件名。每份文件中的字段名和原值各占一行，用冒号分开。

第一份记录

    站点：北门
    负责人：林青

第二份记录

    负责人：杨澄
    站点：南门

选择这两份原件，问“这两份材料里，每个站点的负责人是谁？”即可看到以下两行。

    北门｜林青
    南门｜杨澄

每份原件对应一行，顺序与选择顺序相同。字段顺序显示在任务检查区。“来源”列出每个值在原文中的行号。空行计入行号，前导零与重复记录保留。原件没有所问字段时会暂停。若字段有多个候选，可根据行号消歧。补充只允许选现有值，不能改变来源、添加操作或把只读任务变成写文件。

仅支持可明确拆分的逐份原文问题。请使用原有字段名。英文标签允许 ASCII 字母大小写不同。别名、复杂统计、时间条件、筛选、排序、改写和跨文件关联不在这一核对路径中。未命中时仍可能由原有模型流程处理，不能据此认定所有回答都完成了逐项查证。

## English

Choose two to six local UTF-8 text records, with one label and value per line. For instance, each document could contain `Station: Elm` and `Lead: Robin` on separate lines. Ask “Who is the lead for each station?” in Smart mode.

Supported read-only questions return one row per input, in selection order. The task view shows the column order. Sources shows the original line for each field. ASCII letter case may differ between the question and the labels. A missing or ambiguous value stops the answer. When prompted, choose a line from the listed candidates. This cannot add new inputs, supply an invented value or authorize file creation.

Use the actual source labels. Requests involving calculations, filters, sorting, rewriting or joins may follow other reasoning paths. Line references confirm what the selected files contained at execution time.
