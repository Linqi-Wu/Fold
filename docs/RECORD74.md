# 核对报告遇到重复字段时 · Repeated fields in a report

假设两份文件都列有订单号。你让折页核对订单号并新建报告，其中一份文件却有两行「备注」。这可能是同一笔订单的两条备注，也可能是两笔记录。折页会先暂停，请你判断。

1. 在任务卡点击 **核对单条记录**。对照显示的文件名和原文行号，检查原件中有几条记录。序号按你选择附件的顺序排列。
2. 只有在确定这份文件只包含一条记录时，才勾选确认框，点击 **仅确认记录**。两条备注都不会参与核对。这一步不会创建文件。
3. 点击 **重新审批**。重新检查来源和报告名称后，选择 **批准新建报告** 或拒绝。上次的批准已经失效。
4. 保存后可在原对话[重新核验报告](REPORTCHECK73.md)。核验检查报告内容，不重新读取来源。

**无法判断时请取消。** 如果文件确实包含多条记录，请先另行整理原件。只有一份原件的一个未查询字段恰好重复两次时，折页才会提供这种确认。若重复的是你要核对的字段，仍须明确选择原文行。来源已变或目标已被占用时，折页不会按原计划写入。

## English

Suppose you ask Fold to compare the order ID in two files and save a report. One input contains two Notes lines. They might be two notes for one order, or belong to different records. Fold stops for your decision.

1. Select **Review single record**. Check the original file using the displayed name and line numbers. File numbers follow your selection order.
2. If you are sure there is only one record, tick the confirmation box and confirm. Neither repeated value is used. This step creates no file.
3. Choose **Review again**. Check the sources and report name, then approve or decline the new plan. The previous approval has expired.
4. After saving, you can [recheck the delivered report](REPORTCHECK73.md) in its original chat without reopening its inputs.

Cancel if you are unsure. If there are several records, prepare separate inputs first. This confirmation is available only for one unused label repeated twice in one source. A repeated field that you actually asked to compare still requires choosing the original line. A changed input or an occupied destination prevents the planned write.
