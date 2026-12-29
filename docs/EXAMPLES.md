# 操作示例 / Examples

[折页首页](../README.zh-CN.md) · [Fold home](../README.md) · [首次运行 / First run](ALPHA.md)

以下练习只使用虚构数据。请在新的本地工作区中测试。部分核对规则依赖中文，因此两种界面都使用同一条中文请求。

Use a fresh local workspace and synthetic data. The Chinese examples below exercise language-specific patterns. Keep the prompts in Chinese even with the English interface.

## 核对两份货号 / Match two item codes

在工作区里新建两份 UTF-8 文本，各写一行。启用本地双模型，打开新的智能对话。

Create two UTF-8 files in the workspace, each containing one line. Start a fresh Smart chat with the local model pair loaded.

| 文件 / File | 内容 / Contents |
| --- | --- |
| `入库.txt` | `货号：Q-190` |
| `拣货.md` | `货号：Q-190` |

> 请帮我仔细核对一下《入库.txt》和「拣货.md」里的「货号」。两份原值完全一致才新建“复核.txt”，正文只写一次原值。

The request allows creation of `复核.txt` only when both values match. The new file should contain the original code once.

建议给文件名加引号，尤其是名称含空格、连接词或操作词时。如果折页要求澄清，请明确标注原件与目标。无模型试玩可能无法识别带有附加限制的口语请求。

Quote filenames, especially when they contain spaces, conjunctions or action words. If Fold asks for clarification, label the source files and the destination explicitly. The model-free demo may need help with conversational requests that include additional restrictions.

1. 检查待审批计划中的原件、字段和目标。先取消一次，确认没有生成新文件。
   Inspect the sources, field and destination in the plan. Cancel once and verify that no file appeared.
2. 在新对话里再次发送请求。同意前确认目标文件尚不存在。执行后打开新文件，检查正文只有 `Q-190`，并回查两份原件。
   Try again in a new chat. Verify that the target name is unused before approving. Read the new file and check both originals.
3. 换一个空白工作区，把第二份样例中的货号设为 `Q-191`。重复核对，预期能看到来源与差异位置，且没有新文件。
   Repeat in a different empty workspace with `Q-191` on the picking list. Expect a mismatch with file and line references and no output file.

“是否一致”只是在问结果。希望新建文件时，请说清条件、目标文件名和内容。也可以分行列出原件，再用“两份原件”指代。不要用旧对话中的“那几个文件”代替当前来源。[更多条件和限制](PROJECT56.md)

Asking whether the codes agree grants no permission to create a file. State the creation condition, filename and contents. You can list the sources on separate lines and refer back to that list in the same message. [See the supported patterns and limits](PROJECT56.md).

### 原件只读与整项只读 / Source and task restrictions

在空白工作区用上面的两份同值样例，每次从新对话开始。可取消待批计划，不必真的写文件。

Use the matching samples above in a clean workspace. Start a new chat for each variation. Cancel any pending plan without creating the file.

| 在原请求末尾追加 / Append to the request | 应看到的行为 / Expected result |
| --- | --- |
| 原件本身保持只读。 | 可提请另建复核文件，原件不变。A separate file may be proposed. Both originals stay intact. |
| 核对后如有出入，只在对话中提示。 | 同值仍可提请新建，冲突只指出证据。Only mismatches stop creation and trigger a diagnostic reply. |
| 本次只读，不要新建。 | 只核对，不提请新建。Read and compare without proposing a write. |
| 只允许查看文件名。 | 不读取正文，不新建。Leave all contents unopened. |

“是否相同”是问题。若再附加日期、其他字段或外部确认条件，单字段核对不能证明这些条件成立。遇到这种情况，请检查折页给出的停写说明。

Asking whether values match does not authorize creation. A single-field comparison cannot establish a calendar condition, a second field or another person's consent.

### 混合格式 / Mixed records

在新工作区沿用上面的中文请求。先检查待批计划，再决定是否批准。

In a fresh workspace, use the same Chinese request above with these two files. Inspect the pending plan before approving it.

**`入库.txt`**
~~~text
交接记录
备注：
货号 = Q-190
~~~

**`拣货.md`**
~~~text
# 拣货明细

| 品名 | 货号 |
| --- | --- |
| 杯架 | Q-190 |
~~~

原值在第 3 行和第 5 行。批准后应只新建 `复核.txt`，正文恰好是 `Q-190`。若第二份原值改成 `Q-0190`，应报告冲突并停写。若第一份再多一行同名字段，应停止。

The values are on physical lines 3 and 5. Only `复核.txt` may be created after approval, with exactly `Q-190`. A second value of `Q-0190` must cause a mismatch. A repeated label must stop the operation, even if both occurrences match.

仅限 2–6 个具名 UTF-8 文本原件、一个明确字段和单条记录。支持简单的单行键值、带分隔行的单数据行表格，或以“字段、值”为表头的键值表。多条记录、未标明的续行、同名字段、隐藏字符或不可信指令会阻止自动写入。

Use 2–6 named UTF-8 text files, one exact field and one record per file. For tables use a header, alignment row and a single data row, or explicit `Field` and `Value` columns. Ambiguous continuations, repeated fields, multiple records, hidden characters and unsafe instructions stop the copy.

### 如果折页需要澄清 / If Fold asks for clarification

- **编辑原请求 / Edit original request** — 检查标出的原句，补上缺失的细节。Review the highlighted wording and fill in the missing detail.
- **本机核对理解 / Check interpretation locally** — 核实模型识别的文件用途和原文。Inspect the recognized file roles and wording. This check does not start a task.
- **本机模型整理 / Suggest with local model** — 若有此选项，请逐项核对草稿后自行发送。When offered, check each constraint and send the revised draft yourself. Review any proposed action separately.

## 先写一份草稿 / Draft first

> 给灯塔组写一封培训邀请邮件，时间：下周五 10:15，地点：东楼 B-2。

检查团队、时间和地点有没有变。主题和署名可自行补齐。这里只生成草稿，不发送邮件。

Check the team, time and venue. Supply the subject and signature as needed. This stays in chat. No email is sent.

> 给摄影社写一则河岸采风活动通知，时间为周四下午三点。

查看草稿和依据，确认没有擅自指定地点。缺失的地点可以保留为 `[地点]`。有严格格式要求时，请提前写明并复查结果。

Review the draft and its assumptions. The venue can stay as `[地点]` until you supply it. Specify exact formatting in advance. Follow-ups and stricter templates depend on the local model.

## 分项指南 / Further reading

[项目协作 / Project collaboration](PROJECT99.md) · [本地检查 / Local checks](CONFORMANCE.md) · [Mac 预览版 / Mac preview](MACOS.md) · [Mac 构建 / Mac build](MAC_BUILD.md)

### 原件与证据 / Records and evidence

- [在选择文件时刷新列表](PICKER83.md) · [refresh the file picker](PICKER83.md)
- [在同一对话补文件名](MISSING82.md) · [supply a missing filename](MISSING82.md)
- [核对两条记录](COMPARE81.md) · [compare two records](COMPARE81.md)
- [找出两段原文的差异](DIFF80.md) · [find differences between pasted records](DIFF80.md)
- [核对两段原文](COMPARE79.md) · [compare two pasted records](COMPARE79.md)
- [核对报告缺少文件名时追问](NAMING78.md) · [asks for a missing report name](NAMING78.md)
- [多文件核对结果保存为 Markdown 表格](TABLE77.md) · [save a comparison as a Markdown table](TABLE77.md)
- [沿用来源后另存最新核对](REUSE76.md) · [save the latest comparison after reusing sources](REUSE76.md)
- [只补充新文件名](RENAME75.md) · [supply a different filename](RENAME75.md)
- [确认单条记录](RECORD74.md) · [confirm a single record](RECORD74.md)
- [重新核验核对报告](REPORTCHECK73.md) · [recheck a saved comparison report](REPORTCHECK73.md)
- [重新核验已交付的原文](RECHECK72.md) · [recheck a delivered text file](RECHECK72.md)
- [补充新文件名](FILENAME71.md) · [choose a new filename](FILENAME71.md)
- [配置模型前新建文本文件](LOCAL70.md) · [save exact text before model setup](LOCAL70.md)
- [追问要保存的正文](SUPPLY69.md) · [ask for the exact text](SUPPLY69.md)
- [按给定文字新建文件](TEXT68.md) · [create a file from exact text](TEXT68.md)
- [追问保存上轮核对结果](SAVE67.md) · [save the last comparison](SAVE67.md)
- [把核对结果保存为新文件](REPORT66.md) · [save a comparison report](REPORT66.md)
- [逐项核对多份原件](MULTI65.md) · [compare records field by field](MULTI65.md)
- [跨文件原值比较](COMPARE64.md) · [exact comparisons across records](COMPARE64.md)
- [直接点名原件查证](NAMED63.md) · [named source lookups](NAMED63.md)
- [选定原件后逐项查证](FIELDS62.md) · [field checks after choosing files](FIELDS62.md)
- [单条记录确认与续跑](RECORD60.md) · [single-record clarification](RECORD60.md)
- [多份原件的自然语言查证](LOOKUP58.md) · [read-only record lookups](LOOKUP58.md)
- [多文件提取与逐列溯源](PROJECT56.md) · [multi-file extraction with line references](PROJECT56.md)

### 选取文件与追问 / Selection and follow-ups

- [智能分流与来源确认](ROUTING61.md) · [source selection in Smart mode](ROUTING61.md)
- [沿用来源追问](FOLLOWUP59.md) · [read-only follow-ups](FOLLOWUP59.md)
- [工作区附件选择](ATTACHMENTS57.md) · [workspace attachments](ATTACHMENTS57.md)

### 任务交付 / Delivery

- [任务理解与交付核验](EXECUTION55.md) · [task and delivery verification](EXECUTION55.md)
- [智能分流与明细复算](ROUTING52.md) · [scoped routing and workbook checks](ROUTING52.md)
- [陌生任务处理](GENERAL49.md) · [delivery checks](GENERAL49.md)

### 表格与计算 / Workbooks

- [表格计算与写入前重放](WORKBOOK53.md) · [replayable worksheet calculations](WORKBOOK53.md)
- [跨表与时钟核对](TRANSFER51.md) · [cross-checks for unfamiliar tasks](TRANSFER51.md)
- [交付核验与表格复算](DELIVERY50.md) · [verified file delivery and table calculations](DELIVERY50.md)

### 对话与观察 / Conversations and observation

- [对话记忆](MEMORY48.md) · [long chat recall](MEMORY48.md)
- [历史对话](HISTORY47.md) · [local chat history](HISTORY47.md)
- [文件、来源与代码变更](PANELS47.md) · [files, sources and Git snapshots](PANELS47.md)
- [窗口观察](SCENE46.md) · [Window observation](SCENE46.md)

### 测试与版本 / Evaluation

- [分布式评测与版本校验](GRID54.md) · [distributed checks and core version verification](GRID54.md)
- [工作区范围与盲测说明](BLIND40.md) · [blind evaluation protocol](BLIND40.md)
- [精确提取与受控评测](EVALUATION39.md) · [structured task suite](EVALUATION39.md)
