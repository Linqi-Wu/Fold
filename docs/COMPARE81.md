# 这两条记录一致吗？ · Do these two records match?

在 Windows 的欢迎页点击「核对两段原文」。已完成配置时，在「模型与资源」也能打开。无需下载模型。粘贴两条记录，各占一个输入框。

**原文 A**

```text
门号：007
班组：晚班
时间：18:22
```

**原文 B**

```text
班组：晚班
门号：7
容量：36
```

输入「这两条记录一致吗？」并开始核对。两边合计 4 个字段，有 3 项差异，记录不一致。结果只显示数量和结论。若要看差异所在行，请再问「有哪些差异？」。若要看门号的两个原值，请问「两段文字的门号是否一致？」。

| 你想知道什么 | 可以这样问 | 答案包含什么 |
| --- | --- | --- |
| 整体是否相同 | 这两条记录一致吗？ | 核对总数、差异项数和结论 |
| 哪些地方变了 | [有哪些差异？](DIFF80.md) | 差异字段、变化类型、原文行号 |
| 某个值是否相同 | [两段文字的门号是否一致？](COMPARE79.md) | 指定字段的两侧原值、行号和结论 |

每侧一条记录，每行用冒号分隔字段名和原值。字段顺序不影响结果。忽略值两端空白，保留内部空格、大小写和前导零。只在一侧出现的字段各算 1 项差异。两边合计最多 12 个不同字段，至少有 1 个共同字段。重名、空值或格式不明确时，先检查输入。请勿粘贴口令。

只处理手动填写的两条记录。打开表单不会自动粘贴或提交，核对不写入聊天历史。请在关闭表单前看完结果。试用 Excel 汇总可在「免模型试用」进入，使用内置模拟数据。其他智能任务仍由规划和视觉两个模型协作完成。

## English

On the Windows welcome screen, choose **Compare two texts**. After setup you can find the same tool in **Models & resources**. Input two records, one per box, with one label and value per line. No model download is required.

| Left | Right |
| --- | --- |
| Gate: 007 | Shift: Night |
| Shift: Night | Gate: 7 |
| Time: 18:22 | Capacity: 36 |

Ask “Do these two records match?” The answer gives just the verdict and counts. Three of four fields differ. Ask “Which fields differ?” to see labels and line numbers or “Compare Gate in both texts.” for the two Gate values.

A change in field order is fine. Values are compared exactly after trimming outer whitespace, so 007 and 7 differ. A missing label counts as one difference. The two records must share a label, with at most 12 distinct labels between them. Fix duplicate labels, blank values or ambiguous lines before trying again. Avoid pasting secrets. Opening the form does not read your clipboard or submit anything. Comparisons stay out of chat history.
