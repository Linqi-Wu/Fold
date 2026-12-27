# Fold 40 · 工作区与盲测

选择「智能选择」，把本次允许折页读取的材料单独放进本地工作区。智能模式可在没有逐个点名文件的情况下读取当前目录内最多六份受支持的非隐藏材料。仅使用本地模型，文件包括 TXT、MD、DOCX、含文字层的 PDF、XLSX 和静态 HTML。普通聊天请选「本地问答」。外部接口、子目录、超出范围的材料请逐个指定。使用前检查工作区，避免混入不相关或敏感的文件。

例如，把两个部门的分时段安排放入工作区，再问“根据这两份安排，下午 14 点到 16 点之间有没有连续 40 分钟可以交接？”可先选择预览，检查读取清单和明确的新文件名。智能模式会在本机提取材料，尝试计算时间交集、日期、数量和有序表格。不同格式、缺字段、含否定的自然语言及复杂条件可能导致错误或停止。报表和数字仍请人工复核。

输出文件仍需控制中心审批。没有自动覆盖、删除或对外发送权限。建议保持纯后台模式。要求视觉保存时使用隔离 Edge 的模拟保存控件，视觉模型提供坐标，界面在点击前核实位置和画面，点击后复核焦点。此流程不等同于操作系统保存对话框。

对于表格，系统尝试区分两端读数、逐项差额和整表合计，支持按多个条件排序后只列出指定字段。对于多份材料，会检查部分单位换算、现行记录冲突和待签核条件。无法核验原文的自由生成内容会停止写入。小模型选择处理方法，确定性工具核算数值，只有一种通过校验的计算方法时优先使用工具结果。复杂语义仍可能选错算法或数据行。

遇到没有适用计算工具的问题，本地模型可提交原文引文、逐步算式和正文。程序核对引文与输入的匹配情况、数字出处和四则运算。校验失败时最多重答一次，仍失败则停止。计算正确不保证选对了公式或字段。没有训练模型权重。仅在单独的合成材料工作区评估此实验功能。

## Evaluation protocol

Freeze the application, configuration and engine before commissioning fresh prompts. The author keeps a separate key and publishes SHA-256 commitments for both splits before the first run. Evaluate A first. Use A for error analysis and engineering. Freeze the candidate before obtaining B. Run the exact same prompts and input bytes on each version without interim grading or edits. Present randomly labelled observations to the independent scorer. Keep failures in the denominator. Split A replays, B first attempts and technical regression tests must remain separate. Treat B as development data as soon as the key is released. Freeze again before requesting any follow-up set C.

For a local replay, use a clean source tree with the Windows dependencies in [BUILD.md](BUILD.md), a verified engine, a private local GGUF pair config, an isolated test path and a secondary monitor. No user files are required. The CLI uses the production controller with background mode and focus sampling. Do not distribute model settings or raw system logs with a report.

```powershell
python -X utf8 -B scripts/blind40.py --part B --sha256 $digest --tasks ..\challenge.json --pair ..\pair.json --engine ..\CpuEngine --out ..\run
```

Each UTF-8 JSON task array contains twelve objects with consecutive IDs (A01–A12, B01–B12, C01–C12 or D01–D12), a natural-language goal, files keyed by local base name and allow set to null or a single explicitly requested new filename. Use strings for text, HTML and document inputs and a rectangular array for XLSX. Only trusted synthetic packages with precommitted digests should be replayed. The driver creates a new folder per case, grants at most the specified test creation via the real approval interface, and records controller responses, errors, file hashes, readbacks, model requests and focus samples. Keys, scores and test-specific solution logic stay out of the driver.

This is a controller-level evaluation on real Windows processes with synthetic data and isolated browser pages. The driver does not exercise the GUI's JavaScript selector, public websites, personal accounts, native Office windows, OS file dialogs or unattended actions on another PC. Sampling is not a complete system audit. Predicting a user’s intended sources from short prompts is fallible. Use specific file names for sensitive work.
