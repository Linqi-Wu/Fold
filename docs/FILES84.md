# 在本机核对两个文件 · Compare two workspace files

Windows v0.88。首次设置、免模型试用或「模型与资源」中选择「核对两个文件」。如果你想直接粘贴原文，可选[核对两段原文](COMPARE81.md)。

## 从智能对话开始

已配置好模型后，在普通「智能」对话里点「＋」，手动选择两份工作区文本记录，输入「这两个文件差在哪儿？」并发送。折页会打开本机预览，按照附件顺序固定两份文件。请检查文件名和问题，点「读取并核对」才会读取。关闭预览后，原始草稿和附件仍在对话框里。若要换文件，关闭后重新选择。

这个入口适用于两份记录的整体核对。涉及指定字段、保存报告、沿用上次来源或其他任务的请求仍由原来的对话流程处理。临时对话、一次性对话和预览模式不启用这个入口。如需确保走本机核对，可直接使用「模型与资源」里的按钮。

### 发送前确认操作

选择附件并输入问题后，先看输入区域的提示。显示「本机预览」时，发送只会打开核对窗口，点击「读取并核对」才会读取原文。显示「在对话中提问」时，发送会把当前问题和选中的附件交给对话流程。如果本来想核对两份记录，请先检查附件数量和类型。只有一份时，可以点「＋」再选一份。

## 找到工作区

如果列表里没有文件，点「显示工作区位置」。路径只在本机临时显示，选中后可自行复制。点「隐藏工作区位置」或关闭核对窗口即可收起。把文件放到这个目录的最外层，等待列表更新。折页不会自动选中文件或读取正文。

## 选择想看的结果

- 问「这两份文件有没有差别？」或「帮我看看这两个文件是不是一样的」，只会得到一致性判断和数量。
- 问「这两份文件有什么不一样？」或「这两个文件差在哪儿？」，还会看到差异字段的名称、差异类型和行号。

核对前注意按钮上方的提示。这个工具每次只处理一种问题。想换文件时，请在列表中重新选择。单独比较一个字段或保存报告，可改用已配置的智能对话。文件核对窗口不会执行附带操作，也不支持更改比较规则。

## 核对失败后检查格式

如果窗口提示记录无法核对，点「重新读取并检查格式」。折页会在本机再读一次所选的两份文件，不修改文件，也不显示原值。提示中的 A 和 B 对应选择顺序。例如，文件 B 第 3 行缺少冒号时，可在原文件中自行核实、修正并保存。若字段重复，先确认它们是否属于不同记录。

格式检查不会给出新的比较结论。想看修正后的结果，请再次点击「读取并核对」。入口限用一次，五分钟后或进行其他操作后可能失效。这时请重新核对。

## 试一次

在当前工作区根目录放两份测试材料，使用 UTF-8 编码。第一份取名「订单.txt」，写入以下两行。

```text
订单号：0042
批次：A
```

第二份取名「收货.md」，写入以下三行。

```text
批次：B
订单号：0042
库位：北区
```

先选择 A「订单.txt」，再选 B「收货.md」。问「这两份文件是否一致？」。核实两边文件名，再点「读取并核对」。结果应为 3 个字段中有 2 项不同。改问「这两份文件有哪些差异？」并再次核对，可以定位批次从 A 的第 2 行到 B 的第 1 行发生变化，库位仅存在于 B 的第 3 行。空行也计入行号。

折页只在你点击核对后读取当前所选两份文件的内容。结果只说明结论、数量或差异字段的名称与行号，不展示原值。每次结果对应那次读取。若随后修改了文件，请重新核对。这个工具不调用模型，不写入聊天历史，也不会新建文件。工作区列表会独立刷新文件名。

### 哪些文件适用

- 每份 TXT 或 Markdown 含一条记录，每行一个字段名和原值，用冒号分隔。两边至少有一个共同字段名，合计最多 12 个不同字段。两边的原值去掉两端空白后严格比较，保留前导零。重复或不清楚的字段需要先核实。
- 每份最多 1,000 个字符，换行统一计一个字符，可带 UTF-8 BOM。请使用已下载到本机的普通文件，不使用链接、云端占位符或网络盘。
- 选择器依据工作区展示列表提供候选，最多列出 100 个文件或目录。仅支持根目录中的简单文件名，扩展名前 1 至 64 个字符，可使用常用汉字、英文字母、数字、下划线、短横线、圆括号和内部空格。无法选择时检查文件名、位置和格式。
- 本功能不合并记录或导出报告。若需要逐项核对指定字段并另存，请使用已配置的[多文件核对](MULTI65.md)和[报告功能](REPORT66.md)。

## English

In Smart chat, check the hint near the input before sending. **Open local preview** opens a review dialog without reading the records. **Ask in chat** sends the question with the selected attachments through the regular chat flow. To compare two records, check the file types and use **+** to add a missing second record first.

In a configured Smart chat, manually attach two workspace records and ask **How do these files differ?** Sending opens a local preview with the two files fixed in attachment order. Check the names, then click **Read and compare**. Close the preview to return to your unchanged draft and attachments. To change the files, close the preview and reselect them.

Whole-record questions can use this shortcut. Named fields, reports and reused sources keep their usual chat behavior. Temporary chats, one-off messages and preview mode do not use this shortcut. The dedicated tool is still available.

Choose **Compare two files** on the welcome screen, in the trial or under **Models & resources**. Place two local UTF-8 TXT or Markdown records in the workspace root. Choose one for A and one for B. Ask **Do these two files match?** or **Which fields differ between these two files?** Check the file names and select **Read and compare**.

If you cannot find your files, click **Show Workspace location**. Select the path to copy it yourself. The path stays local. Use **Hide Workspace location** or close the dialog when you are done. Place the two test records in the workspace root and wait for the list to update.

- **Are these files different?** gives a verdict and counts only.
- **How do these files differ?** adds the field names, the kind of difference and the source lines.

Read the hint before comparing. Ask one question per request. File exports, alternate sources and changes to the comparison rules are outside the scope of this tool.

Use a separate line for each field, such as “Order ID: 0042”. Each file may contain one record of up to 1,000 characters. Use up to 12 distinct fields across both records, at least one in common. Leading zeroes matter. The tool supports simple root-level names, regular local files and an optional UTF-8 BOM. The workspace list includes up to 100 items. Network drives, links and cloud placeholders are unavailable.

The result shows counts or changed field names and line numbers. It omits field values. Recheck after editing either file. No model or chat history is involved. No report is saved.


### When the comparison fails

If a record cannot be compared, select **Reread and check format**. Fold reads just the two selected files again, locally. It does not modify them or show the original values. A and B follow your selection order. Check the indicated line in your editor. For repeated fields, check whether they belong to different records before editing.

The format check gives no comparison verdict. After saving your corrections, select **Read and compare** again to get a fresh result. This single-use option expires after five minutes or another action. Compare again to request a new check.
