# Changelog / 更新记录

## v1.0.0-alpha.37 · Windows source preview

- Withdraw the first candidate. Share filename boundaries between structured decoding and read authorization. Cover similar names, quoted operands, file lists and stop instructions in synthetic checks.
- 撤回首份候选。文件名提取与读前核对使用相同的分词边界。增加相近文件名、带引号的原件、并列清单与停写条件的对照测试。

- Check read restrictions even when the user selects files without repeating their names. Include previews and pending source choices.
- Separate source protection, a complete write veto and conflict-only reporting. Check that an actual field equality condition governs creation. Keep original approval and readback checks.
- Add synthetic controller tests, a portable policy suite and first-answer diagnostics. [Evaluation criteria](docs/EVALUATION.md) · [Results](https://github.com/Linqi-Wu/Fold/releases/tag/v1.0.0-alpha.37).

- 点选附件、预览和待确认来源也要先检查禁读要求，无需用户在正文重写文件名。
- 区分原件保护、全局禁写和冲突时停写。新建必须受明确的字段同值条件约束，保留审批和回读复核。
- 补充控制器对照、便携测试和首答诊断。[查看验收口径](docs/EVALUATION.md)。

## v1.0.0-alpha.36 · Windows source preview

- Fold can check one exact field across documents with headings, notes, equals signs, bullets or simple Markdown tables. It records physical line numbers and stops on ambiguous records. Approval binds the reader version and the original file hashes. [Try an example](docs/EXAMPLES.md).
- 将参数绑定、原件读取、字段核对和写入检查分开。仅在冲突时要求回复文件名与行号，不会改变新文件的正文。旧审批沿用原有语法。
- Support Windows short directory names. Check workspace and state directories before creating storage. 修复 Windows 短路径误拒绝，在创建工作区和数据库前检查目录链接。
- [Independent results / 独立实测](https://github.com/Linqi-Wu/Fold/releases/tag/v1.0.0-alpha.36) · [Method / 评测口径](docs/EVALUATION.md)

## v1.0.0-alpha.35 · Windows source preview

- 中英文首页展示用虚构单据实际生成的待审批计划。新增[操作示例](docs/EXAMPLES.md)、[评测说明](docs/EVALUATION.md)、[路线图](docs/ROADMAP.md)和贡献指引。源码构建只接受审核过的这一张截图。
- The Windows and Linux checks use pinned actions and read-only repository permissions. Both guides distinguish source checks, hardware tests and independent first attempts. The planner, vision model and approval rules are unchanged.

## v1.0.0-alpha.34 · Windows test candidate

- 新对话中核对文本时，先按原文绑定文件与字段。重复出现的同一字段可合并核对，条件中的否定词和独立的禁止写入要求分开判断。创建仍须审批，执行前复查原件。
- Smart text comparisons check the full request against the proposed sources, label and destination. Repeated mentions of one label can refer to the same field. Approval and source checks remain mandatory for creation.

## v1.0.0-alpha.33 · Windows test candidate

- 新的中文智能对话会分别核实读取范围、冲突时停写、原件保护与新文件格式。原话保留，写入仍经审批并复查原件。
- Local Smart comparisons distinguish restrictions on originals from formatting and conditional creation rules. Ambiguous operands stop before inspection. Approval and source checks still apply.

## v1.0.0-alpha.32 · Windows test candidate

- 部分新对话中的中文多文件核对可以只读完成。发现冲突时直接给出原件和行号。原值一致且用户明确要求新建时，折页会单独核实写入条件，绑定原件摘要并等待审批。
- Fresh Smart chats can check a named field across local text records before resolving the output. Conflicts return the file names and line numbers without a write request. A separate creation check binds verified inputs to the approval ticket.

## v1.0.0-alpha.31 · Windows test candidate

- 对部分中文多文件一致性任务，常驻的本机规划模型先提取意图。核验通过就生成待审批计划，保留用户原话及解析记录。
- In a fresh Smart chat, the resident local GGUF planner can interpret a conditional field copy before text routing. Fold checks the scope locally and binds the interpretation to the normal approval plan.

## v1.0.0-alpha.30 · Windows test candidate

- 智能模式的空白新对话可以主动整理部分中文核对请求。仅在来源、字段、目标及两段完整原话都核验通过时展示建议。填入、发送和审批仍由用户决定。
- 修复部分带引号的文件名或字段名被当成观察、任务接管或跨应用指令的问题。对含有额外新建操作的请求收紧手动整理条件。

New Smart chats can offer a locally verified rewrite for some Chinese comparisons. The user controls insertion, submission and approval. Quoted names in supported comparisons no longer act as desktop shortcuts. A second creation instruction can block even a manual rewrite.

## v1.0.0-alpha.29 · Windows test candidate

- 在新对话里，部分中文邀请和时间变更通知会使用明确写出的收件人。改期正文区分原时间和新时间，未给新时间时留空待填。草稿后列出已使用的信息。
- 当全部原件、字段和新建条件都明确时，条件和「才新建」之间的逗号后可以换行。省略正文要求时，受支持的智能模式计划会说明默认只写一次原值，仍需审批。

Fold can address simple Chinese invitations and schedule changes to an explicitly named recipient. A line break after a comma in a supported comparison rule now preserves the same default as a single line. Approval is still required to create a file.

## v1.0.0-alpha.28 · Windows test candidate

- 修复了部分核对请求缺少明确新建条件时仍可能读取工作区、生成普通新建计划的问题。询问是否一致只用于确定要核对的内容。
- 已列出原件时，可把字段写成问句，也可以分开说明目标文件、新建条件和只写一次原值的要求。核对时保留原件顺序、份数和原始字面值。

Fold checks for a comparison before allowing a plain file plan. A question can identify a field without authorizing creation. Supported Chinese requests can give the output name, agreement rule and copy instructions in separate clauses.

## v1.0.0-alpha.27 · Windows test candidate

- 新对话中，部分中文活动通知可直接使用未加引号的活动名和明确指定的收件人。时间和地点缺失时留空待填，撰写依据放在草稿之后。
- 遇到多个收件人、约数、人数限制或附加要求等容易产生歧义的表述时，收紧自动整理范围，保留整条请求让本机模型处理。

Fold can draft a first-turn Chinese notice from a short activity name and an explicit audience. Unknown logistics stay in brackets. The draft formatter now checks for ambiguous boundaries, counts and additional instructions before using a name.

## v1.0.0-alpha.26 · Windows test candidate

- 同一条消息已列出全部原件时，折页可以理解「这组文件」「上面列出的文件」等指代。声明的份数必须和清单相符。只缺一项时，支持在原请求里补充。
- 当附件来源或候选清单不明确时，限制模型复核，避免替用户选择原件。
- 安装清单和程序文件版本统一校验。源码归档、安装文件和安装标记从项目版本生成。分片文档改用通用文件名。

Fold can bind a field to a previously named group in the same Chinese request. History, access limits and ambiguous file groups remain separate checks. Source packaging now verifies Windows version metadata.

## v1.0.0-alpha.25 · Windows test candidate

- 可先说明核对标准，再写满足条件时要新建的文件。折页会检查「通过」指的是哪条标准，并保留原文中的文件名、数量和正文要求。
- 分行列出核对任务时，缺少一项可单独补充。遇到无法判断的附加要求时，折页会尽量指出原句。改完需要重新发送并审批。

Chinese comparison requests can refer back to one explicit equality rule. Sectioned requests can prompt for one missing detail without reopening the file picker. The revised request still needs a fresh check and approval.

## v1.0.0-alpha.24 · Windows test candidate

- 在中文核对请求中按顺序识别编号清单。已列清原件时，可以用「这些文件」或「它们」指代整组。重复、缺项、数目冲突和历史引用仍需确认。
- 修复部分「分别读取」被误解为「别读取」，以及「不用换行」触发重新选文件的问题。需要满足条件后才可读取的原件不会被提前加入这类计划。
- 部分完整核对请求以本次任务或新文件名开头时，可以直接进入正常计划流程。核对不等于授权写入。

Chinese comparisons can refer back to explicitly numbered inputs. Fold checks source counts and handles some false file-selection prompts while retaining access restrictions and separate creation approval.

## v1.0.0-alpha.23 · Windows test candidate

- 支持在同一条中文请求中分行列出原件、字段、新建条件、正文和不一致时的处理方式。其余要求明确时，可单独标出一处未理解的原文。
- 修复新对话以新文件名开头时误判为给旧任务改名的问题。有待处理事项时仍沿用原来的确认流程。
- 延后读取的要求会阻止提前把原件加入计划。部分无法识别的条件抄写请求会在读取前停止。

Multiline Chinese requests can declare file roles independently. A complete request in a fresh conversation can start with its destination. Fold stops additional delayed reads and unsupported copy conditions before opening files.

## v1.0.0-alpha.22 · Windows test candidate

- 多份文件可以各自带上同一字段名。折页按原话逐对核验。字段不一致、文件重复或数量不符都会阻止这类计划。
- 新对话的智能模式可自动用本机规划模型核对一处未解的背景说明。只显示有原文依据的理解结果，保留完整请求，不打开原件，不提交任务。
- 支持部分由多句组成的活动提醒。没有原稿时，简短邀请的起草依据不再声称保留了原有措辞。
- A comparison can repeat the same quoted field beside each named file. The parser checks every pair.
- In a fresh Smart conversation, Fold can check one unresolved passage with its local planner. The read-only check leaves the entire request intact.
- Supported event reminders can span multiple sentences. Invitation notes no longer claim to preserve wording from an absent original.

## v1.0.0-alpha.21 · Windows test candidate

- 简短的中文会议邀请可直接给出带主题等待填项的草稿。能完整识别的活动提醒保留组名和时间，遇到另有格式要求的请求交给模型处理。
- 一条请求中列全文件和字段后，部分口语化表达可直接获得待审批计划。仍有没理解的句子时，折页会尽量选中原句，减少重复选择文件。
- Short Chinese invitations can start with an editable subject. Supported reminders preserve the supplied group and time. Extra formatting instructions stay with the model.
- Additional ways of naming files and a field can reach plan review. A locally identified unresolved clause can be highlighted even when a count refers to the named files.

## v1.0.0-alpha.20 · Windows test candidate

- 短公告保留文种，部分未指定细节的邀请函、邀请邮件使用可填写草稿。要求保留空格时，折页保留模型返回的首尾空格。历史被裁剪后，不再将追问当作新对话套用短通知模板。
- 文件核对可从更多自然问句中区分字段与提问用语。请在批准前检查字段，特别是名称本身含有“字段”“这一栏”等字样时。
- Short announcements retain their requested heading. Simple invitations can use fill-in drafts. Follow-ups no longer trigger a new-chat draft when older messages fall outside the context budget.
- Smart can separate some unquoted field names from the surrounding question. Check each proposed field before approving a plan.

## v1.0.0-alpha.19 · Windows test candidate

- 对话开头只说活动名称和延期、改期或取消时，部分中文通知会单独列出撰写依据。若草稿夹带未提供的细节，折页会改用简短通知。多轮对话和自定格式仍由模型处理，请检查成稿。
- 智能选择能从分开的问句和陈述中提取核对对象，也能识别更多“原样抄一次”的写法。单独的问句不会触发新建文件。
- For supported short Chinese notices, Fold separates the draft from its basis and can fall back to a minimal notice. Check custom formats and follow-ups carefully.
- Smart can identify a field and its sources in separate clauses. A comparison question alone never authorizes file creation.

## v1.0.0-alpha.18 · Windows test candidate

- 文字对话优先给可用草稿，再说明关键假设。要求精确格式时，提示模型只输出所需内容。
- 智能选择中，若已指定原件、单一字段、完全一致才新建的条件和文件名，部分请求可省略正文要求。在审批卡上核对默认值。交付后可查逐行依据。
- 通过智能选择发起简单分组汇总，明确工作簿和两列后可直接审核只读计划。仍需授权才能读取。
- Chat asks the local model to draft first and respect exact output constraints. This is guidance, not a guarantee of model accuracy.
- For supported exact comparisons, Smart can propose a single copy of the original value when the body is unspecified. Review the rule before approving and inspect source lines after delivery.
- A simple grouped sum started in Smart can proceed to read-only review once the workbook and columns are clear. Reading still requires authorization.

## v1.0.0-alpha.17 · Windows test candidate

- 分行给出新文件、来源和条件时，折页会核对所有份数和来源编号。填写了完整来源的部分请求可以单独补充缺失信息。
- 收紧裸字段和新文件名的边界，避免把额外限制或命名用语误当成名称。含糊时请使用成对引号。
- Numbered sources and an explicit creation rule can be separate from the field and filename. All stated counts must agree. Some incomplete requests now prompt for the missing detail.
- Ambiguous bare names and field modifiers stop before a plan. Use paired quotes to preserve literal boundaries.

## v1.0.0-alpha.16 · Windows test candidate

- 核对请求可以分开描述字段、来源位置、原值和条件。对明确引用的字段和来源，支持更多语序组合。
- 部分请求会标出未能理解的原句，编辑时自动选中。新增只读的本机核对入口，展示可验证的依据，不替用户删改限制。
- Chinese comparisons can bind quoted operands across a wider range of word orders and separate declarations.
- Select the first identifiable unclear passage while editing. An optional read-only check shows file roles and evidence from the original wording. It cannot replace the request or authorize a task.

## v1.0.0-alpha.15 · Windows test candidate

- 中文核对请求可以先说新建条件，再列出来源和字段。能识别单独说明的冲突停写要求，并核对原件数量。
- 本机模型可明确放弃整理。若提供建议，折页分别验证角色、相等条件与写入依据，仍需用户检查、发送和审批。
- Chinese comparisons support a leading condition, explicit source counts and a separate stop rule for conflicting values.
- Optional local review uses a structured response. Fold checks roles and evidence independently and distinguishes a declined suggestion from a malformed response. Sending and approval stay separate.

## v1.0.0-alpha.14 · Windows test candidate

- 核对任务可以分开说明来源、数量、字段和新建条件。支持文件名逐行列出，审批前请核对每个文件的角色。
- 本机整理未生成可用草稿时，界面会根据会话、服务或核验状态提示下一步。可以编辑原请求，已有输入受到保护。
- Chinese comparisons can now bind source lists, counts, fields and creation conditions across separate clauses. Use one filename per line under a source heading.
- Local review distinguishes expired requests, service failures, incomplete responses and mismatches in roles or evidence. Restore the original into an empty composer and review it before sending.

## v1.0.0-alpha.13 · Windows test candidate

- 中文核对请求可以混用多种成对引号。文件列表中相邻且带引号的来源可以用逗号分隔。引号不匹配时请先校正。
- 本机模型整理后逐项展示来源、字段、一致条件、新文件和正文。折页检查来源顺序、目标文件和原文依据，建议仅在当前规划模型会话内有效。发送和审批仍需分别确认。
- Chinese comparisons accept mixed paired quotes and comma-separated quoted source names. Correct mismatched pairs before trying again.
- Local suggestions show five details for review. Fold checks source order, the destination and evidence in the instruction, and binds each offer to one planner session. Sending and approving remain separate steps.

## v1.0.0-alpha.12 · Windows test candidate

- 核对多份文件时，可把文件和字段放在动作之前，后续再用数量和代词指明原值。只提问或只要求停写，均不足以新建文件。条件、字段或名称有歧义时请加引号并重新说明。
- 识别本次核对与保存上次结果的区别。当前任务有读取限制或原件数量不符时，提示检查对应信息。
- Chinese file comparisons now resolve quoted operands and subsequent references to the same field or set of files. A question or veto alone cannot authorize creation.
- Current comparisons and requests to save earlier results now receive separate guidance. Check access restrictions and the source count when prompted.

## v1.0.0-alpha.11 · Windows test candidate

- 折页就绪后，常见的中英文功能询问直接显示当前模式的用法。普通问答仍由本机模型处理。
- 多文件核对支持分行说明字段、来源和处理条件。仅询问是否一致、只说明不一致时停写，或新文件名有歧义时，不会据此新建文件。
- 修复离线分片评测工具拒绝 Alpha 版本号的问题。
- Once Fold is ready, common questions about its capabilities receive a local guide to the selected mode. Ordinary chat still uses the local model.
- Chinese comparisons can specify the field, sources and condition separately. Questions, vetoes and ambiguous names alone cannot authorize a new file.
- The offline evaluation tool now accepts Alpha version numbers.

## v1.0.0-alpha.10 · Windows test candidate

- 核对同一字段时，支持先说字段、先列原件或把核对动作放在句末。检查「二者」「三者」等数量与文件清单是否一致，避免把代词误当成字段名。仍需审批新建计划。
- 条件核对的常见补充提示按界面语言显示，去掉遮挡输入区的重复提示。对话模型会收到当前所选模式的说明，帮助区分本次文字回复和工作台能执行的操作。
- A conditional copy can now identify quoted roles in more Chinese word orders. Collective references must match the number of sources. Creation still requires approval.
- Common clarification prompts follow the selected locale and no longer cover the composer with duplicate alerts. Chat guidance distinguishes the current response from actions available in Smart mode.

## v1.0.0-alpha.9 · Windows test candidate

- 部分条件核对请求可以点「本机模型整理」。建议与原文并列显示，由用户选择是否填入空白草稿。请求中没有明确给出的字段或文件不会加入草稿。
- 修复部分带引号的核对请求被当成固定正文，以及部分近似条件被当成普通写入的问题。
- Added optional local review of a single quoted comparison request. Fold checks the model's interpretation against the original names and offers a draft for manual review.
- Kept fully bound comparisons on the approval path and stopped unsupported conditions from being mistaken for ordinary writes.

## v1.0.0-alpha.8 · Windows test candidate

- 条件核对请求只缺一项信息时，可直接补充字段、新文件名、一致条件或正文要求。补充按钮只改草稿。提交后会重新检查原件和审批范围。
- 改进跨句字段引用、连续列出的带引号文件名与同值条件识别。修复部分文件名、字段名被截短，以及部分近似或变换条件被误列为普通写入计划的问题。
- When one detail is missing from a conditional copy, Fold can offer a focused draft edit. Resubmission checks sources and approval scope again.
- Chinese requests can refer to a field across sentences and list quoted filenames together. More ambiguous filenames, transformed values and approximate conditions are blocked before approval.

## v1.0.0-alpha.7 · Windows test candidate

- 中文请求支持把核对条件和原值写入合在一句话里，也可以在多行中分别指定输出文件名、字段和原件。数量与列出的文件不一致、要求截取字段或近似比较时，会要求复核。
- 如果请求缺少核对条件，普通智能对话提供「编辑原请求」入口。已有草稿会保留。编辑后需要手动发送，批准前不会写入。
- Chinese requests can combine the comparison and the value to copy, or specify the filename, field and sources on separate lines. Fold checks the source count and blocks more ambiguous transformations and approximate comparisons.
- In eligible Smart chats, **Edit original request** restores an incomplete request without replacing a draft or sending anything. The user must submit the revision and approve its plan.

## v1.0.0-alpha.6 · Windows test candidate

- 核对多份原件时，可先说输出文件、分行列出条件或明确要求不一致就停止。修复了部分把有条件新建误当作普通写入计划的问题。在识别出条件但无法确定来源、字段或目标时，折页会要求澄清。
- Conditional copies now accept a destination first, separate clauses and explicit stop instructions. The planner blocks more incomplete or ambiguous requests that previously produced ordinary write proposals. The supported scope remains one unchanged field in two to six named text records.

## v1.0.0-alpha.5 · Windows test candidate

- 支持对 2 至 6 份指定的文本记录核对一个字段。审批后逐份查原文，全部原值相同才新建指定文件。任务暂停时，区分可以继续、需要补充和应当重新发起的情况。
- For explicit Chinese requests, compare one field across two to six named text records. A new file requires approval and exact agreement across all records. The task view distinguishes a resumable pause from a clarification or a required restart.

## v1.0.0-alpha.4 · Windows test candidate

- 对明确指定来源、字段和输出格式的中文摘录任务，按要求排列原值并保留原文行号。原件缺项或存在歧义时暂停交付。提到先前发送的材料时提示选择来源，普通命名问题留在对话中。
- Preserve requested order, literal values and line evidence in explicit Chinese extraction requests for structured TXT and Markdown records. Stop on missing or ambiguous values. Distinguish references to previously shared material from general naming advice.

## v1.0.0-alpha.3 · Windows test candidate

- 对工作簿按单元格类型和数值核验，保留文本编号，拦截意外工作表、公式和数值变化。改进新文件名、带反引号的文件名和保护原件指令的识别。
- Validate Excel values and cell types at creation and preflight. Preserve text identifiers and reject extra worksheets, formulas or altered values. Recognize explicit output labels and inline filenames in scoped Chinese requests.

## v1.0.0-alpha.2 · Windows test candidate

- Parse explicit Chinese source lists and a named destination together. Keep approval, input hashes and final file readback in the existing workflow.
- Check numeric ordering, preserve explicitly requested source order and retry a malformed local point response once. Recheck the memory budget before a rapid restart.
- 中文来源和输出文件名统一解析。保留原审批、原件指纹和成品回读。检查真实数值排序和指定的摘录顺序。视觉模型只返回单个坐标时限本机复查一次。快速重启仍需通过资源检查。

## v1.0.0-alpha.1 · Windows source preview

- First public source preview of the frozen v0.99 desktop application. No feature changes. The CI file is provided as an inactive example.
- 首次公开冻结的 v0.99 Windows 应用源码。应用功能保持不变，持续集成配置以未启用的示例提供。

## v0.99 · Windows RC

- 新增小型 Python 项目分析、下游影响提示、跨目录函数协作与联合测试。支持 Git 索引对照和确认导出本地补丁。保留多文件加密恢复及双模型配置。
- Inspect local Python imports and downstream effects, test linked functions across folders, compare working bytes with the Git index and export a patch after confirmation. The existing dual-model configuration and protected multi-file recovery remain available.

## v0.98 · Windows

- 代码协作支持同一目录下 2 到 4 个 Python 文件。逐个核对差异、运行独立和联合用例后，可确认整组写回。新增加密回退副本及重启后的手动恢复。
- Review a batch of 2–4 Python functions in separate files. Compare individual and combined examples before confirming writes. Inspect the encrypted local undo copy after restart.

## v0.97 · Windows

- 普通文字对话等待回复时可以排队追问、新开对话或撤回待发消息。最多保留八条，按顺序仅作本地文字问答。临时对话、文件、工具、待审批操作与一次性记忆不排队。紧急停止或工作区切换时撤回待发内容，关闭折页不会保存队列。
- 修正点击输入框时焦点留在其他窗口、停止后一直显示理解中，以及发现智能体时无法区分客户端和接入方式的问题。
- Queue up to eight text follow-ups or start a new conversation during a reply. Pending messages stay in memory and can be withdrawn. They run one at a time without tools. Stopping or switching workspaces clears pending messages.
- Restore click-to-type after startup, clear rejected requests and distinguish local detection from Codex registration.

## v0.96 · Windows

- Add Codex function edits, local before/after tests, confirmed writes and session undo.
- 新增代码协作，支持单函数差异、同题对照测试、确认写回和会话内回退。

## v0.95.1 · Windows

- Register Codex, refine a draft, and save and verify a new local text file from Collaboration.
- 协作台支持单独登记 Codex、逐次确认修改请求、保存并校验工作区文本文件。

## v0.95 · Windows

- Add optional Codex drafting and Cursor review with per-send previews and separate permissions.
- 新增协作台，支持 Codex 起草和 Cursor 复核，逐次预览并单独授权。

## v0.94 · Windows

- Add local private agent records, per-note sharing, optional replies, masked previews and revocation.
- 新增助手私有记录、逐条项目共享、留言权限、脱敏预览和撤销。

## v0.93 · Windows

- Add per-chat memory layers, project groups, note expiration and local recall preview.
- 支持逐层开关、命名项目、技能经验便签、到期排除和本地引用预览。

## v0.92 · Windows

- Add Permissions with scoped rules, preview and confirmation, access checks, redacted activity, revocation and emergency stop. External accounts remain disconnected.
- 权限中心支持按助手和目标授权、试算、查看记录、撤销和紧急停止。外部账号仍未连接。

## v0.91 · Windows

- Agent center shows both local model roles and five external assistants. Add, change or remove a preference without connecting an account or granting access.
- 智能体中心统一显示本地双模型与五个外部助手。添加、修改或移除接入偏好时，不会连接账号或授予权限。

## v0.90 · Windows

- Discover local agent clients on request. Shared hosts count once. No account or task access is granted.
- 在模型与资源页和首次设置页只读发现本机智能体，同一桌面端只计一次。检测不会授予账号或任务权限。

## v0.89 · Windows

- Fixed five help links in standalone builds. Developer-only guides now point to the source archive.
- 修复独立版里五处失效的帮助链接。仅随源码提供的文档现已标明查找位置。

## v0.88 · Windows

- Show the next action for attached files before sending in Smart chat.
- 在智能对话中选择附件后，发送前即可查看下一步操作。

## v0.87 · Windows

- Get local format guidance after a failed file comparison. Rereading requires a separate click.
- 文件核对失败时可单独点击重新读取，检查格式并获得修正提示。

## v0.86 · Windows

- Preview a comparison in Smart chat before reading two selected records. Keep the original draft and attachments.
- 在智能对话中手动选择两份记录并询问是否一致或具体差异。发送后先预览，确认后才核对。保留原始草稿和附件。

## v0.85 · Windows

- Ask whether two files differ for counts, or how they differ for locations. Show the local workspace path on request.
- 核对两个文件时可以按需查看工作区位置。问“有没有差别”只给结论和数量，问“差在哪儿”可定位具体字段和行号。

## v0.84 · Windows

- Compare two selected local text records on demand without models or chat history. Return counts or field names and line locations.
- 手动选择两份本地文本记录并确认读取，即可核对数量或定位差异。无需模型，不保存到聊天历史。

## v0.83 · Windows

- Refresh the file picker in place. Keep the name list separate from task selection and preview updates.
- 选择文件时可直接刷新列表。查看任务或预览计划不再为更新界面重复扫描工作区。

## v0.82 · Windows

- Ask for a missing filename when the user supplied a quoted body and an explicit file type. Require a new approval before writing.
- 给出引号内原文和文件类型后，可在同一对话补文件名。预览后单独批准，保留原文，不覆盖同名文件。

## v0.81 · Windows

- Compare two records directly from the welcome screen and ask whether they match to see counts without field names or values.
- 欢迎页可直接核对两条记录。问「这两条记录一致吗？」只看结论与数量，按需再查差异明细。

## v0.80 · Windows

- Find differences across two records, distinguish changed and missing fields and trace them to their original lines.
- 免模型核对时可以直接查找差异，区分原值不同和单侧缺少字段，保留对应行号。

## v0.79 · Windows

- Compare two pasted records during setup or from Models & resources. Check values and line numbers locally without chat history or inference.
- 在免模型试用和模型与资源页核对两条记录，显示原文与行号，不写入对话历史。

## v0.78 · Windows

- Supply a missing comparison report name in the same chat. Review the selected files and approve before creating a new file.
- 核对报告缺少文件名时，可以在原对话补名。重新核对所选原件，单独批准后才新建文件。

## v0.77 · Windows

- Request a Markdown table for an approved comparison report. Keep literal values, field verdicts and physical line citations.
- 核对多份原件时，可明确要求新建 Markdown 表格。保留各项原值、结论及原文行号。

## v0.76 · Windows

- Save the latest comparison after an explicit reuse of verified files. Review the retained selection and approve a separate report.
- 明确沿用来源后，可以单独请求另存最新核对。审批前会显示保留的文件数量。

## v0.75 · Windows

- Let users supply a fresh comparison report name after a collision. Bind approval and historical verification to the exact comparison and prompt.
- 另存核对结果时若文件名已占用，可以补充一个新名字。审批和交付核验会检查原始核对及重名记录。

## v0.74 · Windows

- Resolve a repeated unused field in one selected source during a comparison. Require fresh approval before creating the report.
- 新建核对报告时允许用户确认单条记录。重复的未查询字段不参与计算，确认后须重新审批。

## v0.73 · Windows

- Recheck an approved comparison report, including reports saved in a follow-up. Current inputs stay closed.
- 从原对话重新核验已审批的核对报告，支持追问保存的报告，不重新读取来源文件。

## v0.72 · Windows

- Recheck a completed TXT or Markdown delivery on demand from its original chat. Show the check time and keep the original record intact.
- 在原对话中按需重新核验已交付的 TXT 或 Markdown 原文，标明核验时间，保留交付记录。

## v0.71 · Windows

- When a filename is taken, accept one new name in the same chat and ask for approval again. Keep the original file intact.
- 新建原文遇到重名时，在当前会话补充一个新名字，重新审批后新建文件并回读。

## v0.70 · Windows

- Let first-time users review and approve one new text file before model setup. Restrict this path to local text and fresh approvals.
- 独立版首次配置时可先预览并批准新建文本文件，限定原样正文和当前会话的审批。

## v0.69 · Windows

- Ask for the exact body when a user refers to prior prose. Require a fresh preview and approval in the same conversation.
- 用户指代上一段话时先询问正文，补充后重新预览并单独审批。

## v0.68 · Windows

- Prevent output-only requests from implicitly reading workspace records. Preview exact text before creating a new file.
- 仅给出目标不再自动选取原件。可预览用户给定的正文并批准新建文本文件。

## v0.67 · Windows

- Save the last verified comparison from the same conversation with separate approval.
- 支持追问保存刚才的核对结果。审核时重新确认上轮原件，单独批准新建。

## v0.66 · Windows

- Save a verified comparison as one new text or Markdown file after approval.
- 确认原件和文件名后，新建单项或逐项核对报告并回读。

## v0.65 · Windows

- Compare fields independently across text records. Recheck citations before storing an answer.
- 逐项核对多份原件，保存答复前再次核验证据行号。

## v0.64 · Windows

- Compare one field across text records, report exact differences and cite the source lines.
- 逐份比较同一字段，保留原值并标出来源行。

## v0.63 · Windows

- Verify values against named text records or a uniquely resolved source in Smart mode.
- 明确点名文件或只有一份可用原件时，按原文查证并标出行号。

## v0.62 · Windows

- Check an exact field in a selected text record and cite the source line. Recover the question after an unsuccessful attachment request.
- 选定原件后核对字段并标注原文行号，附件请求失败时可恢复问题。

## v0.61 · Windows

- Route general questions to chat and ask for sources before reading ambiguous file references.
- 普通问题直接对话。来源不明确时保留草稿，请用户选择文件。

## v0.60 · Windows

- Resume a read-only lookup after confirming that a repeated, unused label belongs to a single record.
- 未提问的字段重复时，可核对原文、确认只有一条记录，继续只读查询。

## v0.59 · Windows

- Recheck a field using explicitly reselected sources from the last verified read-only task in this chat.
- 可在同一对话中沿用上轮已核实的来源，按选择顺序复查原文字段及行号。

## v0.58 · Windows

- Verify everyday read-only questions about individual text records and show the source line for each field.
- 直接用中英文询问多份文本记录。对明确的逐项问题核对原值与物理行号。

## v0.57 · Windows

- Keep workspace attachments separate from instructions and verify the selected inputs before reading files or routing to a model.
- 将工作区附件与要求分开保存。预览前核对选定文件，拒绝范围有冲突的请求。

## v0.56 · Windows

- Extract one row per explicitly named text file in mention order. Verify each field against its original line and request a new approval after resolving a conflict.
- 按提及顺序从多个文本文件逐列提取原值。核对每列的原文行号，遇到冲突后重新审批。

## v0.55 · Windows

- Bind explicit output requirements to approved workspace tasks, compile supported table requests and verify repaired drafts and final deliveries.
- 在审批时记录明确交付要求。支持列名驱动的精确表格计算，正文写入前可重新起草一次，交付前再次核验。

## v0.54 · Windows

- Distribute synthetic calculations across isolated workers and reconcile the original results against one frozen manifest.
- Check the shared Windows payload before release and support offline daily-core migration with backup and rollback.
- 支持跨主机分片、回执校验与缺项统计。统一日用和独立版的共用文件清单，迁移前校验并备份，支持回滚。

## v0.53 · Windows

- Separate worksheet calculations from model replies. Check two plans before writing and add portable Python regression tests.
- 改进来源、交付目标和条件识别。独立生成两份表格计划，程序计算并在写入前重放。新增可离线运行的跨平台回归。

## v0.52 · Windows

- Restrict contextual routing to local, approved workflows and check supported numeric workbooks against their sources.
- 改进本地任务分流、否定动作判断和受支持表格的独立复算。

## v0.51 · Windows

- Compare source rows by key, check signed differences and clock offsets, validate explicit output columns and locate conflicting cells.
- 核对跨表标识、带方向的差额、钟差和指定表头，澄清时指出核算冲突的位置。

## v0.50 · Windows

- Check named outputs at planning and completion, distinguish content filters from file permissions and recompute supported tables before writing.
- 在计划与完成时核对交付文件，分开判断内容筛选与文件授权，写入前复算支持的表格。

## v0.49 · Windows

- Bind named sources and targets before inference, separate review from drafting hints, and check explicit structure before writing.
- 先绑定用户指定的来源与目标，按任务条件复核正文，保存前检查段落、字段和表头。

## v0.48 · Windows

- Align the two Windows cores. Add bounded long-chat recall, inspectable sources, workspace notes, one-time quotes and controls to correct, pause or exclude memory.
- 两个 Windows 版本共用任务与问答核心。支持长对话回看、来源追溯、确认便签、单次引用、修正、暂停和排除。

## 0.1.0-alpha.14 · Build 47 · Windows

- Save and resume local chats, search and pin conversations, and use temporary chat. Each conversation links to workspace tasks, source excerpts and read-only Git snapshots.
- 支持历史对话、全文搜索、置顶、临时问答，以及与对话关联的文件、任务来源和只读 Git 快照。

## 0.1.0-alpha.13 · Build 46 · Windows

- Added independent local OCR, region checks for stale decisions, bounded label history and separate labeling of rule-based hints.
- 新增本机文字核对、过时建议拦截、短期画面记忆与重复提示过滤，标出建议的依据与来源。

## 0.1.0-alpha.12 · Build 45 · Windows

- Added opt-in, single-window advice with local vision and planning, change detection, dated notes, pause, stop and expiry.
- 新增只读窗口观察，确认后由本机双模型结合变化给出带时间的建议，支持暂停、停止和自动到期。

## 0.1.0-alpha.11.1 · Build 44.1 · Windows

- Separated quoted destinations and source references. Narrowed read-only handling of negated purchases and physical coverage. Added independent extraction of literal cost, group and timing conditions and multi-field row validation.
- 修正带引号的产物名称识别，区分只读比价、物理尺寸和真正的操作请求。增加组合条件提取和行内多字段校验。修订版使用已知样例复测，盲测记录仍对应第 44 版。

## 0.1.0-alpha.11 · Build 44 · Windows

- Added bounded subset optimization, ties and feasibility checks. Smart writes recheck approval and compare the rendered document with the reviewed content before creation and on resume.
- 增加有限组合求解、并列和无解检查。智能工作区新建文件前及恢复时，会再次核对批准范围、材料和实际待写文件。

## 0.1.0-alpha.10.1 · Build 43.1 · Windows

- Added bounded integer selection, integer scaling checks and single-wrap counter tables. Extended checks for stock direction and status exclusions.
- 增加有限库存组合、整数等比缩放和单次回绕计数表复核，补充入出库方向和状态筛选。对已公开样例的回归结果单独记录。

## 0.1.0-alpha.10 · Build 43 · Windows

- Bind quoted inputs and output separately. Check peak usage, running balances and integer allocations. Reopen incomplete work for clarification with fresh approval.
- 智能选择可区分指定来源与新文件，复算时段峰值、流水和整数分配。在原任务补充条件后，写入前要重新审批。

## 0.1.0-alpha.9 · Build 42 · Windows

- Check explicit arithmetic, time spans, bounded output requirements and numeric workbooks. Pause unresolved creation requests before writing.
- 智能模式增加算式与时段核算、成品格式校验和工作簿复算。信息不足或结果冲突时暂停写入，提示补充条件。

## 0.1.0-alpha.8 · Build 41 · Windows

- Follow-up build adds dimension checks and reversible conversions for explicitly named spreadsheet fields, plus weighted-mean and character-count evidence.
- 追加修复为指定列的单位换算增加量纲检查与反向核验，补充加权均值和字符计数工具。

- Smart local tasks now have a review milestone, bounded arithmetic tools, an independent model review pass for free text, and validation before committing a result.
- 智能模式把本地证据、受限计算、内容复核与写入分开。明确拒绝外部动作的查询可在只读范围内分析，程序继续禁止执行这些动作。

## 0.1.0-alpha.7 · Build 40 · Windows workspace reasoning

- Smart mode can use a small local working set without requiring the user to quote every source. The local GGUF pair remains configurable. File creation still requires an exact destination and approval.
- Windows 智能模式新增受限工作区读取、时间交集与数值核算、原文核对、条件澄清和盲测回放。仅需聊天时请使用本地问答。

## 0.1.0-alpha.6 · Build 39 · Windows extraction and evaluation

- Adds the Chinese exact extraction command to Smart and Basic plan modes. Existing approval, source checks and exclusive creation remain in place.
- Windows 增加单来源精确提取与 100 项受控任务评测。另有 6 项独立挑战和 9 项控制中心检查，分开计分。

## 0.1.0-alpha.5 · Build 38 · Windows on-demand inference

- Windows supports one CPU model at a time for the pinned 1.5B and 2B pair. The default resident presets and local API settings remain available.
- Windows 首次安装新增轻量双模型轮换。每次启动重新校验权重，验证工具调用和图片定位，每次请求后释放模型进程。

## 0.1.0-alpha.4 · Build 35 · Universal setup

- One Windows x64 package with CUDA detection, an independent CPU runtime, pinned model files, resumable downloads and paired capability checks.
- 首次启动按设备推荐双模型。确认一次后自动下载、校验、加载和测试，失败时保留已校验的文件。

## 0.1.0-alpha.3 · Build 34 · Local test candidate

- Check 14 tasks, 2 recovery scenarios and 6 safeguards in the bilingual benchmark view.
- Recognize common money formats, Excel export requests and inclusive thresholds. Verify single identifier lookups using the linked page.
- 新增双语公测验收和逐项记录，改进金额识别、导出指令、门槛判断与本地网页唯一编号核验。

## 0.1.0-alpha.2 · Build 33 · Local test candidate

- CPU and CUDA packages, paired memory and commit checks, profile previews and a CPU fallback preset.
- Retry setup or install into an unused sibling directory without modifying the old installation.
- 分离 CPU 与 CUDA 安装包，增加双模型硬件预算、兼容参数与保留旧目录的安装恢复。

## 0.1.0-alpha.1 · Build 32 · Local test candidate

- Bilingual first-run checks, paired model suggestions, an offline workbook exercise and separate tool and image checks.
- Optional local diagnostics preview and a first-run feedback template. No automatic submission.
- 中英文首次引导、双模型配置建议、免模型 Excel 示例、双端能力验证及可选本地诊断摘要。

## Build 31 · Local release candidate

- English and Simplified Chinese interface, Windows display-language detection, persistent override and localized setup and tray.
- Source-only archive, reviewed path list, Windows CI definition, locked Python inventory and bilingual documentation.
- Offline tests now use isolated state and bundled synthetic tasks.
- Preserves the dual-role model hub, desktop controls, approvals and background execution from build 30.

第 31 版新增中英文界面与系统自动适配，整理源码、测试和本地构建，保留双模型架构。当前为本地验收版本，尚未公开发布。
