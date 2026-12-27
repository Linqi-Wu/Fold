# 逐项核对多份原件 · Field-by-field comparisons

Windows v0.65

在「智能」模式的工作区里选择 2 至 6 份文本或 Markdown 文件。每个文件包含一条记录，每行一个标签和一个值，用冒号隔开。

例如，订货单中记录了「订单号：0042」和「批次：A」，签收单写的是「批次：B」和「订单号：0042」。先选订货单再选签收单，然后问「分别核对两份附件中的订单号和批次是否一致」。也可以直接问「逐项核对“订货单.txt”和“签收单.md”中的订单号和批次是否一致」。

```text
订单号：一致｜批次：不一致
订货单.txt｜0042｜A
签收单.md｜0042｜B
```

- 一次可比较 2 至 6 个字段。按提问顺序显示各列。每一项只有在所有所选原件中的值都相同时才会显示「一致」。打开「来源」可查看每个值的原文行号。原件的字段排列顺序可以不同。
- 只需核对一个字段时，可以问「两份附件中的订单号是否一致？」。详见[单项比较](COMPARE64.md)。
- 只去掉值两端的空白，保留大小写、前导零和内部空格。0042 和 42 不一致。核验成功表示结论可由原文验证，即使某些值不同。
- 出现缺失、重复或预览后原件发生变化时，请核对原件或按提示澄清。系统不会以别的标签补齐缺失的值。不支持列与列之间的比较、单位换算、近似匹配或追加发送操作。
- 若发现保存的证据与原文快照不符，交付前会停止。回看历史不会重新打开原件，原件更新后请重新发起任务。

## English

Select two to six local TXT or Markdown files in Smart mode. Use one record per file with one label and value per line, separated by a colon. Ask “Compare Order ID and Batch field by field in both attachments.” You can also name the files directly, as in “Do Order ID and Batch each match in Order.txt and Receipt.md?”

```text
Order ID: Match｜Batch: Mismatch
Order.txt｜0042｜A
Receipt.md｜0042｜B
```

Each column compares the same field across all selected records. Request two to six labels in the desired order. Open Sources to check original line numbers. Verification can succeed even when the records differ. For [one field](COMPARE64.md), ask “Is the Batch the same in both documents?”

Fold trims surrounding whitespace but keeps case, internal spaces and leading zeros. It does not convert units, compare unrelated columns or send the result. Resolve missing or repeated labels and changed originals before relying on a result. Stored evidence is checked before delivery. History shows snapshots, so start a new check for updated files.
