# Fold / 折页

**v1.0.0-alpha.34** · Windows · Local test candidate · [简体中文](README.zh-CN.md)

Fold pairs local planning and vision models for desktop tasks. Test with synthetic documents in an isolated workspace. Check every proposed file and review the result.

**Say what should happen in each case.** In a fresh Chinese Smart chat, you can protect the originals, ask for a new file if the values match, and request only a diagnosis if they differ. Fold checks the original request, keeps read restrictions in force and requires approval for creation. See the [comparison examples](docs/PROJECT56.md).

**From a message to a reviewable plan.** Try the [Chinese comparison example](docs/PROJECT56.md) in a new Smart chat with a resident local GGUF pair. The planner reads just the message. Fold verifies permission, source names and the requested field before reading. It can report a mismatch immediately, with file names and line numbers. Only a matching set with a verified creation rule and destination can reach approval. Approving a plan triggers a second check. The original message remains in your chat.

**Start with a draft.** In a new chat, try **给灯塔组写一封培训邀请邮件，时间：下周五 10:15，地点：东楼 B-2。** Fold can address the invitation to the named team, keep the supplied time and venue, and leave the subject and signature for you to fill in. The draft and its basis stay in the conversation. No email is sent. Requests with exact formatting or multiple recipients rely on the local model.

**A question about matching values needs a separate creation rule.** In supported Chinese requests, asking whether a field agrees can identify the field. Tell Fold explicitly when to create the file. If the rule is missing, Fold should ask before inspecting the workspace. See the [example and limits](docs/PROJECT56.md).

Try **给摄影社写一则河岸采风活动通知，时间为周四下午三点。** In a new chat, Fold can draft a short Chinese notice using the club and activity names, keep the time as written and leave `[地点]` for you to fill in. The draft stays in chat. Check the details before sharing it.

After naming the originals in a single Chinese request, you can [refer to the list](docs/PROJECT56.md) when naming the field. Fold checks which files you mean before asking you to select them again. References to older conversations and unnamed attachments still need clarification.

You can state an exact comparison rule before describing what to create if it passes. For [supported Chinese requests](docs/PROJECT56.md), Fold links the two statements and keeps the proposed action subject to approval.

In Chinese file comparisons you can list the originals under a heading, then refer to them collectively. Fold checks the list and its count before proposing a new file. See the [numbered example](docs/PROJECT56.md).

For a Chinese conditional copy, you can put the field, source list, destination, creation rule and content on separate lines. See the [multiline example](docs/PROJECT56.md). If Fold cannot interpret one extra instruction, it may highlight that part for you to clarify.

When a comparison contains one unresolved passage, a fresh Smart conversation may check it once using the local planner. This step does not open documents or start a workflow. Select plan preview to skip automatic review. Check the [scope and examples](docs/PROJECT56.md) before approving any plan.

For a simple meeting invitation or event notice, Fold explains which facts it used after the draft. Put unusual names in quotes. Follow-ups and requests with extra conditions, strict wording or a custom format depend on the local model.

Once Fold is ready, ask “What can you do?” for a quick guide to the selected mode. For a Chinese comparison, quote each filename and the field, then say when Fold may create a file and what it should contain. See the [examples](docs/PROJECT56.md). If **Suggest with local model** appears, compare the listed sources, field, condition, destination and contents with your request. Edit and send the draft yourself, then review the plan before approving.

[Build from source](docs/BUILD.md) · [Try the offline demo](docs/ALPHA.md) · [Safety](SECURITY.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

When a Chinese comparison stops, Fold may highlight a passage it could not interpret. **Edit original request** selects that passage in your original text. **Check interpretation locally**, when available, shows the file roles and exact wording the planner recognized. Read all constraints before revising. This check cannot produce a replacement draft or start a task.

If a [conditional copy](docs/PROJECT56.md) is missing one detail, Fold can help you fill in the field, new filename, match condition or output format. Review the revised draft before sending it. The [CI example](docs/checks.example.yml) is inactive. Testing on a second Windows x64 device is pending.

## What's included

Short Chinese invitations can start with a fill-in draft. Specify any exact wording, spacing or formatting you need. Check the result for invented details and missing constraints, especially in long chats where an earlier turn may fall outside the model's context.

For a short Chinese notice at the start of a chat, Fold can separate the draft from its basis. If you only mention a postponed meeting and the draft assumes the venue is unchanged, Fold can substitute a brief notice using the stated change. Check the model's wording on follow-ups and requests with extra details or format constraints.

Start with a short request such as “Draft a meeting postponement notice.” Fold asks the model to draft first and explain important assumptions afterwards. Specify an exact format if needed. Check the result for accuracy.

For simple grouped sums in Smart, selecting the workbook and both columns can take you straight to a read-only plan for approval. For supported [conditional copies](docs/PROJECT56.md), review the proposed default in the plan and inspect individual source lines after delivery. Fold still needs the scope, condition and permission.

The Windows v1.0.0-alpha.34 preview includes [project collaboration](docs/PROJECT99.md), Python import analysis, cross-file tests and Git patch export.

- **Records and evidence**  [refresh the file picker](docs/PICKER83.md) · [supply a missing filename](docs/MISSING82.md) · [compare two records](docs/COMPARE81.md) · [find differences between pasted records](docs/DIFF80.md) · [compare two pasted records](docs/COMPARE79.md) · [asks for a missing report name](docs/NAMING78.md) · [save a comparison as a Markdown table](docs/TABLE77.md) · [save the latest comparison after reusing sources](docs/REUSE76.md) · [supply a different filename](docs/RENAME75.md) · [confirm a single record](docs/RECORD74.md) · [recheck a saved comparison report](docs/REPORTCHECK73.md) · [recheck a delivered text file](docs/RECHECK72.md) · [choose a new filename](docs/FILENAME71.md) · [save exact text before model setup](docs/LOCAL70.md) · [ask for the exact text](docs/SUPPLY69.md) · [create a file from exact text](docs/TEXT68.md) · [save the last comparison](docs/SAVE67.md) · [save a comparison report](docs/REPORT66.md) · [compare records field by field](docs/MULTI65.md) · [exact comparisons across records](docs/COMPARE64.md) · [named source lookups](docs/NAMED63.md) · [field checks after choosing files](docs/FIELDS62.md) · [single-record clarification](docs/RECORD60.md) · [read-only record lookups](docs/LOOKUP58.md) · [multi-file extraction with line references](docs/PROJECT56.md)
- **Selection and follow-ups**  [source selection in Smart mode](docs/ROUTING61.md) · [read-only follow-ups](docs/FOLLOWUP59.md) · [workspace attachments](docs/ATTACHMENTS57.md)
- **Delivery**  [task and delivery verification](docs/EXECUTION55.md) · [scoped routing and workbook checks](docs/ROUTING52.md) · [delivery checks](docs/GENERAL49.md)
- **Workbooks**  [replayable worksheet calculations](docs/WORKBOOK53.md) · [cross-checks for unfamiliar tasks](docs/TRANSFER51.md) · [verified file delivery and table calculations](docs/DELIVERY50.md)
- **Conversations and observation**  [long chat recall](docs/MEMORY48.md) · [local chat history](docs/HISTORY47.md) · [files, sources and Git snapshots](docs/PANELS47.md) · [Window observation](docs/SCENE46.md)
- **Evaluation**  [distributed checks and core version verification](docs/GRID54.md) · [blind evaluation protocol](docs/BLIND40.md) · [structured task suite](docs/EVALUATION39.md)

[Mac compatibility preview](docs/MACOS.md) · [Building the Mac app](docs/MAC_BUILD.md)

v0.37 adds low-memory serial inference, optional loopback APIs and installation diagnostics on macOS. Windows and Mac share model selection, download checks, server settings and API validation. The Mac preview covers new text notes, Finder and TextEdit. Build 36 reached the main window on Intel Catalina. Build 37 still needs native testing and Apple validation. This source targets Windows v1.0.0-alpha.34.

[Run the 22 local beta checks](docs/CONFORMANCE.md)

[简体中文](README.zh-CN.md) · [User guide](docs/USER_GUIDE.md) · [Build](docs/BUILD.md) · [Privacy](SECURITY.md) · [License](LICENSE)

Fold is a Windows desktop assistant with separate planning and vision roles. The planner proposes tools and steps. The vision model locates controls for supported tasks. Fold uses application APIs and Windows controls where available, asks before scoped actions, and checks the result after each step.

**v1.0.0-alpha.34 · Local testing · Windows x64 and ARM64.** The source archive contains no model weights, user data, executable installers or Python runtime. It is intended for testing on disposable inputs. Read the limitations below before using real documents.

## Try it

**[Installer choice and hardware checks](docs/HARDWARE.md)** · For split builds, choose Fold-Setup-v1.0.0-alpha.34-x64.exe or Fold-Setup-v1.0.0-alpha.34-ARM64.exe for your system. Windows 11 ARM64 requires x64 app support. On first launch select **Download & enable both** to fetch a matched pair. Fold validates both models before saving. The offline demo and manual setup remain available.

**[First run and feedback](docs/ALPHA.md)** · Select **Try without models** to preview and verify a sample Excel file offline before configuring either model.

1. Follow the [build instructions](docs/BUILD.md) to create a local installation. Open Fold and select a planner and a vision model. Local GGUFs and compatible loopback APIs can be mixed.
2. Select **Check settings**, then **Apply and save**. Start with a test document in Workspace. Request a summary, review the input and proposed new path, then approve one run.
3. For a desktop task, choose a trusted window by its complete title. Check the preview. Avoid forms that submit automatically. Stop if a control or effect differs from your intent.

## What works

- File tasks, multi-step planning, human approvals and checkpoint recovery
- Window controls, visual grounding, demonstrated routes, reusable skills and cross-app sequences
- A local MCP plugin manager, scheduled work and separate safety benchmarks
- Model discovery, paired memory estimates and resumable public GGUF downloads
- English and Simplified Chinese UI, with Windows display language detection and a persistent override

## Boundaries

The interface language does not translate user data or change a model's language ability. Some intent rules and task templates expect Chinese. A screenshot can include private information. Background mode avoids global input in supported flows, while other applications can still change focus or trigger actions on their own. External plugins run with your Windows privileges. Review [operating limits](SECURITY.md) and the [dependency notices](THIRD_PARTY_NOTICES.md).

## Develop

Run from a Windows terminal at the repository root using CPython 3.12 x64.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-build.txt
.\.venv\Scripts\python.exe -B scripts\test.py
.\.venv\Scripts\python.exe -B scripts\build.py --out ..\Fold-local
~~~

The last command checks the source list, dependency inventory and tests, then produces a local source ZIP and SHA-256 file. The optional installer build needs separate inputs. See [contributing](CONTRIBUTING.md) and [the code map](docs/ARCHITECTURE.md).
