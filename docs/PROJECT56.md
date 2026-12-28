# 多文件逐列摘录 · Multi-file extraction

## 先理解，再核对 / Interpreting a new request

### 原件保护和新建条件

在空白的智能对话里试试这条请求。

> 帮我核对「样张.txt」和「清样.md」里的“版号”。两份原件只读。原值完全相同才新建「交接.txt」，只写一次原值，不得附加换行或标题。若不一致，指出差异位置，不用写文件。

“原件只读”约束原件，“不用写文件”只针对值不同的情况。两个值一致时，折页会先核实目标和正文要求，再展示待审批计划。如果你的指令是“本次只读，不要新建”，则不会发起写入。“只允许查看文件名”或“等我确认再读”会阻止读取。遇到角色不明确的文件，折页不会试着打开它来猜用途。

The local planner receives the original message. Fold checks source access independently, then identifies which file and which condition a restriction applies to. A mismatch can end the task with a read-only diagnosis. Creating a separate file still requires an explicit destination, a matching rule and approval. A general read-only instruction prevents creation. Permission to list file names does not allow inspecting their contents.

### 早期版本的识别范围

**修订候选 R3。** 在角色明确时，单次列出的文件名可以不加引号。字段可以在指令里再次出现。折页分别检查“原值都相同才创建”和“有冲突就停写”，同时保留原话给规划模型复核。有歧义的文件名请用完整引号。重复命名目标、变换原值和额外交付都可能导致请求被退回。

**Revision R3.** A field can recur in the message. Bare names need unambiguous boundaries. Fold checks positive creation conditions separately from a no-write conflict branch, retaining both for review.

**修订候选 R2。** 陌生说法在本地核实全部文件角色、一致条件与原值复制要求后，可再由同一个本机模型比较原话与候选计划。复核只回答是否等价，无法批准操作。不同意、超时或服务切换都会停止本次解析。规划阶段可以读取已核实的原件来记录摘要，新建前仍需审批。

**Revision R2.** For unfamiliar wording, after local checks on scope, equality and the copy requirement, the same local planner may review the request against the proposed plan. This review can veto the interpretation. It cannot authorize execution. An invalid response, timeout or service change stops the attempt.

在空白新对话中使用「智能选择」，关闭「仅预览计划」。请用测试文件，先不要添加附件或关联代码库。

> 我想比一下「图版.txt」、「封套.md」，关键是“装帧号”这一栏。两份原值完全一致才新建《书卡.txt》，正文只写一次原值。

使用折页启动的常驻 GGUF 双模型时，规划模型先从这条消息里提取原件顺序、字段名、新文件名和复制条件。此时不打开文件，不把文件内容或目录清单交给模型。折页对照原话，先确认读取权限、原件角色和字段。也可以只问「请核对“图版.txt”和“封套.md”的“装帧号”是否一致？」。

核对只在本机进行，保留前导零。原值不一致时直接在对话里列出原件、字段和实际行号，省去确认写入的步骤。原值相同也不会自动新建。目标、原值复制方式和创建条件都核实后，折页才会提交待审批计划。请检查文件清单和规则。批准后复查原件摘要，原件变化或已有同名文件时停止。文字核对无需截图。

此通道支持部分中文说法，要求明确列出工作区根目录的 2 至 6 个 txt 或 md 原件和一个字段。申请写入还需明确指定一个新文件。建议完整引用文件名和字段。已有对话、排队、轮换加载、临时对话、仅预览、附件和外部接口沿用各自流程。其他任务仍使用原有路由。部分旧流程仍会给出可编辑建议。

Try the example in a new Smart chat without attachments, a linked repository or a plan-only preview. With a resident local GGUF pair, the planner sees only your message. Fold checks the read scope and field against the message before inspecting two to six named top-level text files. Read-only comparisons return the result with physical line numbers. For a conditional copy, matching values, an explicit destination and a verified rule are required before asking for approval. Fold checks the source digests again on approval. The original question remains in history. Check the file list and rule before approving. A mismatch stops creation. Text comparisons use no screenshots. Other tasks, temporary and existing chats, queued requests and external providers keep their existing routes.

## 条件可以在逗号后换行 / Wrapping a rule after a comma

在智能模式的一条新请求中试试以下写法。请把三个虚构的原件放在独立工作区里，每份都用单独一行写出 `库位号：0032`。

```text
原件：「竹简.md」、「碑帖.txt」、「拓印.md」。核对这组文件里的「库位号」是否一致？只有三份原值完全一致，
才新建「入库卡.txt」。
```

这两行和写成一行采用相同的正文默认值。确认计划中显示了「默认只写一次原值」再审批。若一份写的是 `032`，应停写并报告冲突。这个默认值限本地模型的智能模式、明确加引号的文件名和字段、相邻的完整条件与新建动作。预览、临时请求、使用附件或中间插入额外要求时，请把正文要求写明。

In a single local Smart request, the comma and line break above connect the condition to a named creation action. Fold can propose the original value once as the entire file. Check that the plan discloses this choice before approval. Different raw values must stop delivery. For previews, temporary requests, attachments or additional instructions, state the content explicitly.

## 把核对问题和新建条件写在一起

> 原件：「面板.md」、「底座.txt」和「背板.txt」。
> 请核对这组文件里的「色号」是否一致？
> 新文件名：「色卡.txt」。新建条件：三份原值完全一致。原值只写一次。

最后一行也可以写成「三份原值完全一致才新建一个“色卡.txt”。只把原值写一次。」核对问题指出要看的字段。另写的新建条件决定能否生成文件。少了条件或份数不符时，请补全原请求。已经写清条件的任务在规划时可能读取指定原件，新建仍要审批。若原件的值分别是 `007`、`7`、`007`，折页应报告冲突并停写。

In the example, the field question selects the color code. The separate rule requires the same original value across all three files. The plan may read the specified originals. Creation still needs approval. Different spellings such as `007` and `7` must stop delivery. Recheck the selected originals, field and rule before approval.

## 当多份原件一致时才写入

### 清单指代示例 / Referring to a source list

> 原件：「封面.md」、「封底.txt」和「书脊.txt」。
> 请逐份核对上面列出的文件中的「印次」。
> 这三份原值完全一致才新建「印次条.txt」。正文只写一次原值。

在同一条消息中先列出所有原件，再指出要比对的字段。可以把第二句换成「请核对这组文件里的“印次”」。也可以写「请逐份核对这几份的“印次”」。新文件不计入原件。请明确写出全部原件必须满足的条件。「这几份」只能在这里指代原件，不能代替条件中的确切数量。

List all originals before referring to the group in a single request. State the exact comparison rule separately. Fold checks the group size without counting the output and still requires approval before creation. A reference to a previous conversation or an unspecified subset can trigger a clarification.

### 分句示例 / Referring to a condition

> 请核对「仓单.txt」和「装箱单.md」里的「箱号」。
> 通过条件：两份原值必须完全一致。
> 核对通过后才新建「箱签.txt」。正文只写一遍原值。

在同一条消息中写出原件和字段，再给出一条明确的核对标准。新文件名和正文可以单独成句。「通过」必须有明确的定义。计划需要审批，遇到不一致会停下。不要把额外审批、稍后才可读取等限制当作可省略的背景。

Give the files, field and one exact match rule in the same request. A reference to passing the check needs a definition. Review the plan and approve it separately. Differences block creation.

### 编号示例 / Numbered inputs

在新对话里一次发送以下内容。原件数量必须和清单一致。序号从一开始，逐行递增，标记保持一致。

```text
原件共两份：
一、「领用单.md」
二、「发放单.txt」
请核对这些文件里的「物品编号」。
两份原值完全一致才新建「编号条.txt」。正文只写一次原值。否则不建。
```

先列出全部原件，再用「这些文件」或「它们」指代整组。请把新文件名放在指代之后。如果还有上轮材料、只允许读取部分文件或必须先确认，折页会停止或要求重新确认。请在批准前核对完整范围。

Send all lines together in a fresh chat. Number the originals consecutively from one. Put the full list before the collective reference, and name the new file afterwards. Check the proposed sources and destination before approval.

### 分行示例 / Multiline example

在空白新对话中，下面几行可以作为同一条请求发送。文件名、字段名使用成对的引号。可以先写目标文件，也可以先列出原件。

```text
新文件名：「展览登记.txt」
原件：「借展单.txt」和「入库表.md」
核对项：「展品号」
新建条件：两份原值完全一致
正文：只写一次原值
不一致时：不要新建
```

分行解析最多处理 600 个字符、20 个短句，只覆盖明确的原值核对请求。若写成「只有两份原值一致，才新建这个文件」，条件和动作要相邻。不能在条件成立后才允许读取原件。生成计划时可能需要读取指定的文件，请在审批前核对计划。确认后仍需以执行结果和来源为准。

Send the lines together in a fresh Smart conversation. Independent declarations may change order. Keep an explicit condition next to its consequence. The additional parser covers up to 600 characters and 20 clauses. Planning may read the named originals. Check the plan before approval and verify the receipt afterwards.

### 一句话说明 / Single request

在本地智能模式中列出 2 至 6 份 TXT 或简单 Markdown 文件，指定一个字段和一个新文件名。每份原件应只有一条记录，每行仅含一对字段名和值。可以这样提出中文请求。

> 读取东库.txt、西库.md，核对箱号，仅当完全相同时，写入新文件 复核结果.txt，只写原值。

也可以用口语说出关心的字段，给每个文件名和字段加上引号。「这两份」指本条请求中列出的两份原件，数量要相符。

> 我关心的是「东库.txt」和「西库.md」的「箱号」。这两份原值完全一致才新建「复核结果.txt」。正文只写一次原值。

每个文件也可以分别注明字段。请写出相同的完整字段名，不能一处写「原箱号」另一处写「箱号」。

> 核对「东库.txt」的「箱号」与「西库.md」的「箱号」。这两份原值完全一致才新建「复核结果.txt」。正文只写一次原值。

如果计划可用，请核对后单独审批。遇到未能解释的条件时，折页可能会选中相关语句。修改后会重新核对整条请求。请保留原有的读取限制。

也可以先问要核对的字段，再说明原件和新建条件。问句只提供核对对象。新建文件仍需明确的一致条件和单独审批。

> 能帮我核对一下「箱号」吗？来源是「东库.txt」和「西库.md」。只有两份原值完全一致才新建「复核结果.txt」。正文只原样抄这个值一遍。

也可以问“能帮我看看箱号这一栏有没有出入？”，再说明原件和创建条件。这里的字段是“箱号”。若字段的全名就是“箱号这一栏”，请用成对的引号标明完整名称。审批前检查来源、字段和输出文件名。

字段名和动作容易混淆时，请明确标注字段。例如“确认日期是否相同？”可能想比较「确认日期」，也可能想核对「日期」。写成“字段名为「确认日期」”可以消除歧义。

也可以把同一条请求分成几行。每个来源单独编号时，从 1 开始连续列出，每个文件名都加引号。目标文件不计入原件份数。

> 来源1：「北场.md」<br>
> 核对这两份原件的「车位号」。<br>
> 目标文件：「场号.txt」<br>
> 来源2：「南场.txt」<br>
> 新建条件：两份原值完全一致才新建。<br>
> 正文只写一次原值。

如果仅缺少一个条件，折页可能会提供补充按钮。请核对草稿并重新发送。若看到份数不符的提示，请检查输入文件列表和比较条件中的每个数量。更正后仍需单独审批。

In one Chinese message, list quoted sources in order starting at 1. The destination is separate. If a count conflicts, correct the original message. A suggested edit stays in the draft until you send it, and the resulting plan requires separate approval.

可以先说要对照的文件和字段，再说明新建要求。请把条件与操作放在同一条请求中。

> 帮我把“东库.txt”和“西库.md”里的“箱号”对照一下。两边填的要完全一样才建一个新文件“复核结果.txt”，里面只放一次原值。

例如，两份箱号都是 008 时，审批后新文件只包含 008。若一份是 8，另一份是 008，原值不同，折页会停下并说明冲突。如果计划里显示的来源或字段与要求有出入，请勿批准。

For Chinese comparisons, quote each filename and the field. A reference such as “both values” must match the source count. For example, 008 and 8 disagree. Check the proposed sources, field and destination before approving.

也可以分行列出要求。文件名或字段名容易与指令混淆时，用引号标明完整名称。

> 核对项：箱号
>
> 来源：「东库.txt」和「西库.md」
>
> 处理：两份原值完全相同才新建「复核结果.txt」并只写原值。

来源较多时，可以用单独一行写明文件数量，随后每行填写一个完整文件名。请使用相同的列表符号，避免把条件或操作混在文件名中。

```text
请核对以下两份文件：
- 「东库.txt」
- 「西库.md」
字段：箱号。只有两份原值完全一致才新建「复核结果.txt」，正文只写原值。
```

For longer lists, introduce the files on a separate line and use one complete name per line. Use a consistent bullet style. Fold checks the stated count against the names and checks the field, creation condition and output separately.

仅问「是否相同」或说「不同就别写」还缺少允许新建的条件。即使条件完整，也要先核对计划并审批。个别含动作词的名称仍会触发澄清。

In Chinese you can put each requirement on its own line. Quote ambiguous names and state when creation is permitted. Fold still needs approval, and may ask about names that contain action words.

字段和文件名都加引号时，也可以先说要查的字段，或把核对动作放在最后。

> 核对「箱号」在「东库.txt」和「西库.md」中的值。只有两者都完全相同才新建「复核结果.txt」，正文只写原值。

> 把「东库.txt」与「西库.md」里的「箱号」对一对。两份原值完全一致才新建「复核结果.txt」，只写原值。

写明数量时，必须与清单中的原件数相符。若字段名本身是「前者」这类容易混淆的词，请为它加引号。遇到澄清提示时，在对话中补充所缺的信息，检查草稿后重新发送。

For Chinese requests with quoted names, you can put the field before the files or the comparison verb at the end. A stated source count must match the list. Check the sources and proposed destination before approving.

也可以先说明目标文件，再给出条件。若字段名容易与“都”“均”等字混淆，请把字段名单独放在引号中，或分句说明。

> 新建「复核结果.txt」的前提是东库.txt和西库.md的箱号完全一致。只写原值，否则不要保存。

也可以把核对条件和要写入的值放在一句话里。

> 只有东库.txt和西库.md的箱号完全一致，才把该字段的原值写入新文件「复核结果.txt」，正文只写一次原值。

如果文件名开头像动词或介词，或者字段名容易与条件中的词混淆，请用「」标明完整名称。例如「在库.txt」和「当前状态」。使用“这两份”时也要同时列出文件名，份数必须相符。

在普通智能对话里，如果折页要求补充核对条件，可在原消息下点「编辑原请求」。请先保留或处理已有草稿。按钮只把文字放回空输入框，修改后需自己发送，并重新审批。这个入口仅在当前对话可用，切换会话或工作区后失效。附件、临时对话和排队请求不使用此入口。

In an ordinary Smart chat, **Edit original request** can restore an incomplete conditional request to an empty composer. Review and send it yourself. A new plan still requires approval. This action is local to the current chat and workspace and excludes attached, queued and temporary requests.

### 不一致时停止 / Stop on a mismatch

可以把停止条件另写一句，例如“任一份不一致都不新建。”同时写明允许新建的条件和正文要求。数量必须与点名的原件相符。不要让折页自行挑选其中一份。已有目标文件不会被覆盖。

In a Chinese comparison you can give the conflict rule in its own sentence. Include the positive condition and the exact output requirement as well. Name every input, keep the stated count consistent and choose a destination that does not exist.

### 定位未理解的原句 / Find an unclear passage

在空白新对话中使用智能模式时，如果文件、字段、相等条件和写入要求均可核实，只剩一句未理解的背景说明，折页可以自动请本机规划模型复核一次。模型只看到本条原文及核对提示，不能调用工具。折页再次核验模型指出的文件、字段和两处原话后才显示结果。这个步骤不会省略背景说明、读取文件或替你确认。启用「仅预览计划」或在已有对话中发送可避免这次自动复核。

In a new Smart chat, Fold can check a single unresolved passage with a locally managed planner when it can verify the rest of a comparison independently. The model sees only this message and review instructions. Fold checks the file roles and two original passages before showing a result. No tools, file access or approval are involved. Use plan preview or an existing chat to skip the automatic check.

当请求里有无法完整解析的子句时，折页会尝试标出第一处能准确定位的原文。例如，在核对要求中另写一句用途说明，可能会触发提示。输入框为空时，选择「编辑原请求」会恢复整条原话并选中该句。请同时检查其他限制。重复片段、无法定位的片段、需要先选原件的情况可能没有标记。

若出现「本机核对理解」，可以手动请本机模型核对当前这条请求。结果只展示来源、字段、目标文件及原文中关于相等条件和写入动作的依据。这个操作不读取原件、不生成替换草稿，不会重新发送或批准任务。模型可放弃回答。即使核对成功，仍需你保留所有限制、修改原话并重新发送。折页会重新检查完整请求。

When Fold can locate an unparsed clause unambiguously, it highlights the first such passage. **Edit original request** restores the entire message into an empty composer and selects that passage. Review other constraints too. A repeated phrase or a request requiring source selection may have no highlight.

When offered, **Check interpretation locally** lets you start the same review manually. The planner may decline. This read-only check does not open files, suggest a replacement, send or approve a task. Edit the original text, preserving every constraint, and submit it for a fresh check.

### 本机模型整理

本机模型可明确放弃整理。若给出建议，折页会独立核对文件名、顺序、字段，以及原话中分别说明相等条件和写入动作的两段文字。任何一项不符都不会填入草稿。

The local planner can decline. For a proposed draft, Fold checks the names, order, field and separate evidence for equality and writing. This step uses a [structured response from the local server](https://github.com/ggml-org/llama.cpp/blob/999c3ff8f/tools/server/README.md). An unsupported server or a failed check leaves the original request available for editing.

如果没有生成草稿，先查看消息下方的原因。模型不可用时先检查连接，文件角色或原文依据不符时请把来源、核对字段和目标分开写。点击「编辑原请求」可将原话填入空白输入框。已有草稿时先保留自己的修改。折页不会代你重试、发送或审批。

If the suggestion is empty, check the message below your request. Check the local connection after a service failure. For mismatched names or evidence, separate the sources, field and destination. **Edit original request** restores the original text into an empty composer. Keep any existing draft before doing so. You decide when to resend and approve.

例如，输入“帮我对一下「东库.txt」和「西库.md」，关键是「箱号」这一栏。两边原值完全一致才新建「复核结果.txt」，正文只写一次原值。”若折页未能直接识别，原消息下可能出现「本机模型整理」。

1. 点击后，本机规划模型仅收到这条请求和整理要求。整理时不读取原件，不使用历史对话或工具。
2. 逐项核对原文和建议中的来源、字段、新文件名、一致条件和正文。若任何限制丢失，请编辑原请求。点击「填入空白草稿」后仍可修改。
3. 自行发送并检查新的待审计划。未审批时不会执行该计划。

仅支持普通智能对话中的部分中文请求。将各个来源、新文件名和唯一字段分别用成对的引号标明。不同名称可混用「」、“”、‘’、《》、英文双引号和反引号。请连续列出所有来源，避免引号嵌套。整理时折页会核对来源顺序和输出文件名，并从引号外的原文确认一致条件和原值要求。请自行核对其余限制，尤其是何时可以读取或新建文件。

需要由折页启动的本机规划模型。使用外部接口、轮换加载、临时对话、附件或排队时不提供此建议。按钮短时有效且只能请求一次。规划模型或连接发生变化时，请重新提交请求。若无法核实模型的理解，仍可以手动编辑。

**Suggest with local model** is optional. It uses only the current Chinese request and an app-managed local planner. No file contents or history are included. List sources together and quote each name and field separately. You can mix matched pairs of 「」, “”, ‘’, 《》, straight double quotes and backticks. Avoid nesting. Fold checks source order, the target and wording outside the quotes for the comparison and copy requirements.

Compare the five details and the proposed wording with your request, including any restrictions. Choose **Fill empty draft** only if they match. Send the request yourself and review the plan separately. The offer expires, cannot be reused and is tied to the same planner session. External endpoints, rotating models, temporary chats, attachments and queued turns are excluded.

### 只补充缺少的一项

在本机「智能选择」中，关闭「仅预览计划」，可以直接说“核对「东库.txt」和「西库.md」的「箱号」，完全一致才新建「复核结果.txt」。”如果只缺正文要求，折页会在符合条件的计划中标明“默认只写一次原值”。审批时可检查或拒绝。原话保留在对话中。核验完成后，打开「来源」可查看各原件的行号。

默认方案要求每个文件名和字段名都用成对的引号标明，以免把附加要求当作名称。如果正文另有要求，请直接说明。无法核实的格式或附加条件会阻止这类新建计划。预览模式仍保留明确补充正文的步骤。只想保存原值时，点「补充“仅写原值”」，检查草稿再手动发送。

In local Smart mode, leave preview off to use an original-value-only proposal for supported requests like the example above. The files, field, exact-match condition and new filename must be explicit. The proposed body is shown for approval. History preserves the original request. After verified delivery, open Sources to see the supporting lines. Explicit preview still asks you to supply the body.

| 缺少的信息 | 点击后的草稿变化 |
| --- | --- |
| 字段 | 加入字段名占位，替换成原件中的准确名称 |
| 新文件名 | 加入文件名占位，替换成未使用的 TXT 或 MD 文件名 |
| 一致条件 | 加入所有原件的原值完全一致时才新建的要求 |
| 正文要求 | 加入正文只写原值的要求 |

只有在来源已经列明、其他要求可以完整识别时才提供单项补充。出现冲突或额外操作时，请检查整条请求。未替换的占位文字不能作为真实字段或文件名。发送修订稿后，折页重新检查请求，仍须审批才能交付。

If one detail is missing, the second button adds a short Chinese clause to the draft. Replace any highlighted field or filename placeholder, then review the complete request. Fold checks it again when you submit. The button does not send text, approve a plan or create a file.

支持部分中文表达，尚不能理解任意改写。若提示补充信息，请逐项写明来源文件、一个字段、全部一致的条件、新文件名和仅写原值的要求。审批前请检查文件范围和核对条件。不同意计划时请拒绝。

In local smart mode, name two to six single-record TXT or Markdown files and one field. You can put the destination first in the Chinese request. Review the proposed sources and condition. After approval, Fold creates a new file only if all extracted values match exactly, ignoring surrounding layout spaces. It preserves case, internal spaces and leading zeros. Unrecognized wording may need clarification.

批准的是核对与有条件新建的计划。折页会在审批后检查每份原件。“箱号： 008”与“箱号：008”视为相同，字段值两端的排版空白会被忽略。大小写、内部空格和前导零必须相同。三份中即使两份相同，也不能代替全部一致。

核对通过后，新文件只包含一次原值。可在“来源”检查对应行号。若原值不同，任务详情会提示各份材料的行号。缺项、重复项或不可信指令会暂停交付。核对原件后重新发起任务，不能通过挑选部分候选值来满足一致条件。请使用新的文件名，折页不会覆盖原件。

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

**Save only on agreement.** The Chinese example above compares one field in two to six named records after approval. A new file contains the value once, only if all sources agree. Fold trims surrounding whitespace and preserves case, internal spaces and leading zeros. The Sources panel links the value to its physical lines. A mismatch, missing or repeated field, or untrusted instruction stops delivery. Check the sources and start a new task. This rule does not accept a majority vote or a manual choice between duplicate values.

Chinese field extraction requests can also name a single TXT or Markdown record. For example, “读取甲.txt，提取值班员，只回答原值。” returns just the value of 值班员 in chat. When requesting a saved copy, name a new file and approve the preview. With several inputs, specify their order, one row per file and a separator between fields. Select just the files you authorize Fold to read.

In local Smart mode, name two to six UTF-8 text files, each containing one record with a single label and value per line. Use a colon between them. A simple example is `Name: Ivy` followed on the next line by `Shift: PM`.

> Using "North.txt" and "East.txt", create "Roster.txt". In the order listed, one row per file, format "Name|Shift", no header.

Review the selected files and approve creation. Values are copied from the specified physical lines, preserving leading zeros and repeated rows. For a conflict, select one of the listed source lines using the displayed format. For example, `File 2 column 2 line 5` selects line 5 for column 2 in the second file. Review and approve the revised request again. Missing values require a corrected source and a new request.

The Sources view shows the original line numbers for completed extractions. It uses the recorded snapshot. It does not reopen the current files. Unsupported requests can take the existing reasoning route or require clarification. This feature verifies extraction fidelity within its supported format. It cannot establish whether a source statement is true.
