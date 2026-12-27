# 找出两段原文的差异 · Find differences

首次设置时打开「免模型试用」，或进入「模型与资源」。选择「核对两段原文」。把以下两段内容分别放入 A 和 B。无需提供文件名或下载模型。

**原文 A**

```text
货位：0054
班次：白班
库门：丙
时间：08:15
```

**原文 B**

```text
班次：白班
库门：戊
货位：54
路线：BX1
```

问「这两段文字有哪些差异？」并开始核对。共核对 5 个字段，4 项差异。班次相同，只是位置改变。

| 字段 | 原文 A | 原文 B | 结论 |
| --- | --- | --- | --- |
| 货位 | 第 1 行 | 第 3 行 | 原值不同 |
| 库门 | 第 3 行 | 第 2 行 | 原值不同 |
| 时间 | 第 4 行 | — | 仅 A 有 |
| 路线 | — | 第 4 行 | 仅 B 有 |

全量核对只返回差异字段、行号与差异类型，不复述原值。仅想查看某个字段的原值和结论，可改问「两段文字的货位是否一致？」[点名核对示例](COMPARE79.md)

## 怎样比较

- 每侧粘贴一条记录，每行用冒号分隔字段名和原值。空行也计入行号。每段最多 1,000 个字符，问题最多 240 个字符。
- 至少有一个共同字段，合并同名项后最多 12 个字段。只包含 ASCII 字符的字段名不区分大小写。原值只去掉两端空白，区分前导零、大小写和中间空格。
- 结果先按 A 的顺序列出，B 独有的字段排在最后。空值、重名、难以分辨的近似键名或格式不明时，请先核实原文并更正。不会猜测缺失值。
- 只处理主动输入的记录，不读取文件或自动抓取剪贴板内容，不写入聊天历史。关闭后清空。请勿输入账号口令。

## English

Open **Compare two texts** under **Try without models** or **Models & resources**. Paste one record per side and ask “Which fields differ between these two texts?” Values such as 0054 and 54 differ. Moving an unchanged field to another line does not count as a change.

Each side accepts up to 1,000 characters. Write one field per line, separated from its value by a colon. At least one field must be shared. The combined limit is 12 distinct fields. ASCII labels match without regard to capitalization. Only surrounding whitespace is trimmed from values.

The result lists changed fields and fields present on only one side. Blank lines count toward physical line numbers. Values stay out of the whole-record response. Ask for a specific field to see its values. Fix duplicate or incomplete entries and compare again. No inference, file reads or chat history are needed.
