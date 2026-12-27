# 代码协作 / Code changes · Windows v0.98

## 多文件修改

先在「协作台」登记 Codex 命令行。在「代码协作」选择同一目录下的 2 到 4 个文件，或试用双文件示例。每个文件选择一个独立的顶层函数，各函数名必须不同。文件、函数与本地测试限制同下。每个文件填写 1 到 12 条用例，再写 1 到 6 条联合测试，例如 `payable(subtotal(7, 3), 5) == 16`。每行嵌套 2 到 4 次调用，涉及至少两个不同的函数，合计覆盖全部目标。测试组合只在受限进程内调用这些函数，不导入文件或运行项目。

核对完整请求再确认发送。Codex 仅收到要求和选中函数的文本，请检查其中是否含私密内容。单次回复上限 3,200 字符，缺少函数、多出函数或签名变化都会拒绝整组提议。逐项查看差异与本地对照结果。全部新用例通过后才能确认写回。

确认后，折页用 Windows 当前用户加密保存完整原文件、替换函数和文件路径，再逐个替换和核验文件。多文件写入不具备整体原子性。遇到普通写入失败会尝试撤回刚才写入的内容，紧急停止后不再写入。请勿同时编辑并保留独立备份。关闭任务或重启后从「代码协作 → 检查文件状态」手动核对。文件已被另行改动时阻止整组恢复。确认回退只恢复仍是提议内容的文件，原样文件不会重写。确认保留现状则清除回退副本。每个配置目录仅保留一组副本，处理后才能开始新的代码修改。

## 单文件修改

在「协作台」登记 Codex 命令行。打开「代码协作」，选择本机项目中的一个 Python 文件，或创建一个独立的发票示例项目。示例会在折页工作区新建一个目录和 invoice.py。选择文件和创建示例均不自动发送。

1. 写出修改要求和本地用例。每行一个相等判断，例如 `subtotal(7, 3) == 21`。所有用例必须指向同一个函数。接受 1 到 12 个使用字面量的位置参数测试。
2. 检查预览中的函数文本和要求，确认是否发送。只将这些内容交给 Codex，折页不会附带路径、项目中其他代码、对话、记忆或本地用例。请检查注释和字符串中的隐私内容，自动过滤不能识别所有敏感信息。服务商可能处理运行环境信息并使用订阅额度。
3. 审阅逐行差异，再确认运行本地测试。折页只运行选定函数的两个版本，按相同用例比较返回值和类型。通过示例不保证完整项目正确。
4. 所有提议用例通过后，核对完整路径和差异，再明确确认是否替换原文件。应用时会重新核验原内容，在同一目录创建临时文件、替换并读回。不要在其他编辑器同时保存。原文件字节仅留在当前折页会话中，关闭任务、退出或异常终止后无法用此处的回退功能恢复。重要项目请先保留独立备份。回退需要再次确认，若磁盘内容已变化会停止。

## 支持范围

- 固定本地磁盘上不超过 128 KiB 的 UTF-8 .py 文件。可带 BOM，使用统一的 LF 或 CRLF 换行。不接受链接、外部共享目录和多重硬链接。写回核验针对文件正文，不保证保留所有文件系统元数据。
- 每次修改一个独立顶层函数，目标函数不超过 2,400 字符，保留函数名与参数签名。支持常用算术、条件、简单循环、列表推导式和少量内置函数。拒绝导入、属性访问、动态调用、装饰器、嵌套定义及依赖其他模块的函数。超出范围时建议使用普通协作台讨论草稿。
- 对照测试在独立 Python 进程中执行，通过语法白名单和 Windows 作业对象限制资源。只传入函数和用例，禁止额外子进程，进程内存上限 192 MiB，运行时间上限 6 秒。无任意命令、项目脚本或依赖安装入口。不要提交不可信的代码。不会运行整套项目测试。
- 本版仅使用 Codex 作为外部代码助手，原有本地规划与视觉模型的配置不变。不会自动发起外部复核。

## English

For a batch, register Codex in Collaboration and select 2–4 files in the same folder, one independently testable function per file with distinct names. Add 1–12 examples per file and 1–6 combined tests such as `payable(subtotal(7, 3), 5) == 16`. Nest 2–4 calls per line using at least two distinct names and cover every target. The restrictions below apply to each function. Review the complete outbound request. The reply must fit 3,200 characters and contain exactly one replacement per target. All proposed examples must pass before confirmation.

Batch writes are sequential. Fold encrypts a single undo copy of the original files, paths and replacement functions for the current Windows user. Failed writes trigger best-effort compensation. Emergency stop halts further writes. Reopen Code changes and inspect the pending copy after closing or restarting. Restore requires confirmation and matching contents. Independent edits block the entire restore. Keeping the current files discards the copy. Resolve the pending batch before starting another task.

### Single file

Register Codex in Collaboration. In Code changes select a local Python file or create a disposable invoice example. Enter a change request and up to twelve literal examples such as `subtotal(7, 3) == 21`. The function name selects one self-contained top-level function. Review the entire prompt before sending. Only the function and request are included. Check for secrets, including those in comments and strings.

Review the diff and run the same examples against both versions. The restricted Python worker runs a small subset of Python with a six-second limit and a 192 MiB process budget. It does not run the module, install dependencies, or run project scripts. This workflow supports local UTF-8 .py files up to 128 KiB and functions up to 2,400 characters. Imports, attribute access, decorators, dynamic calls and signature changes are unsupported.

Applying requires all proposed cases to pass and a separate confirmation of the file and diff. Keep a separate backup. Avoid concurrent editing. Replacement verifies the bytes, not all filesystem metadata. Undo is session-only and requires the applied bytes to be unchanged. Closing or exiting drops the undo copy.
