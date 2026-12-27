# 对照原件 · Comparing one field across records

Windows v0.64

假设两份工作区文件都记录了型号。智能模式支持以下问法。

- 先选好两份附件，再问「这两份文件的型号是否一致？」
- 也可以直接问「“订货单.txt”和“签收单.md”中的型号一样吗？」

第一行会显示「一致」或「不一致」，后面按选择或提及顺序列出每份文件及原值。打开「来源」查看原文行号。「已核对」说明程序复查过证据，即使型号不一致，查证过程也可以成功。

### 比较规则

- 在 2 至 6 份单条 TXT 或 Markdown 记录中核对同一字段。通过冒号分开标签和原值，每行一个字段。英文标签可忽略大小写。
- 取出原值时去掉首尾空白，然后逐字比较。保留内部空格、大小写、前导零和标点。007 与 7 不一致，1 kg 与 1000 g 也不一致。三份及以上原件必须全部相同才显示一致。
- 缺字段、原件改变或含糊的跨字段要求需要核对。存在多个候选行时请按提示选择原文行。选择只适用于当前任务，不能直接输入新值。
- 此处只核对文本。换算单位、语义匹配、汇总、忽略大小写及附带其他操作的请求超出精确比较范围。请拆开问题，分别处理。原有[逐项查证](FIELDS62.md)和[直接点名文件](NAMED63.md)仍可使用。

## English

Select two to six local text or Markdown files and ask “Is the part code identical in both files?” You can also name files directly, as in “Do Order.txt and Receipt.md have the same part code?”

The first line says Match or Mismatch. Each following line gives the file name and its original value. Open Sources for the output row and the matching line in the original record. A successful evidence check can confirm a mismatch.

Use one labelled record per file and one label and value per line, separated by a colon. Fold trims surrounding whitespace and compares the remaining text exactly, including letter case, internal spaces, punctuation and leading zeros. It does not convert units or infer equivalent meanings. Resolve any missing, duplicate or changed entries before relying on a result.
