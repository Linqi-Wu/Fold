# 把核对结果保存为新文件 · Saving a comparison report

Windows v0.66

在「智能」模式选好工作区内的原件，再写核对要求和新文件名。可以直接使用这样的指令。

- 核对两份附件中的订单号是否一致，将结果保存为“单项.txt”。
- 逐项核对两份附件中的订单号和批次是否一致，将结果保存为“核对结果.md”。

发送后先查看原件名单和新文件名。批准并执行后，折页会核对原件、创建文件并回读。如果显示「待审批」，还不能把它算作交付。同名文件不会被覆盖。原件有变、标签缺失或证据对不上时，折页会停下。若出现多条候选值，请按提示选行并重新确认修改过的计划。

报告内容和[直接在对话里逐项核对](MULTI65.md)相同，例如

```text
订单号：不一致｜批次：一致
收货单.md｜0026｜A
出库单.txt｜26｜A
```

在对应对话的「来源」中查看每份原件的行号。第一行给出结论，第二行开始依次显示各文件的原值。历史只反映当时的文件和核对结果。若文件后来有变化，请重新核对。

支持选定 2 至 6 份单条 TXT 或 Markdown 记录，按冒号分隔标签和值。一次比较 1 至 6 个字段并新建一个 TXT 或 Markdown 文件。只做原文比较，保留大小写、前导零和内部空格。文件名含空格时用双引号括起来。不要附加覆盖、外发、条件写入或单位换算要求。

## English

Select two to six text or Markdown files in Smart mode, each containing one record with one label and value per line, separated by a colon. Try either request.

- Is the Lot the same in both files? Save as "Lot report.md".
- Compare Order ID and Batch field by field in both files. Save as "Comparison.txt".

Review the selected sources and the new file name. Approve the plan and run it. Fold checks the evidence before creating the report, then reads the new file back. A pending review is not a completed delivery. If a label repeats, select the correct source line and review the updated plan. Existing files will not be replaced.

The report contains the comparison verdicts for up to six fields and the original values, one row per file. Open Sources in the same chat to see the corresponding line numbers. History shows the earlier snapshot, so run a new check if the originals changed.

Use one new TXT or Markdown destination. Compare exact values only. Case, internal spaces and leading zeros matter. Unit conversion, conditional writes, overwriting or sending a report are outside this workflow.
