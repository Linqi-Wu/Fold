# 折页协作台 / Fold Collaboration · Windows v0.95.1

打开「协作台」并登记 Codex 命令行。若已选择其他接入方式，请在智能体中心自行切换。预览并确认一条任务，收到回复后可以继续修改或保存。修改仅附上当前草稿和修改要求，收到有效新回复后替换当前草稿。每次发送需要独立确认，可能消耗订阅额度。不会自动运行生成的代码。

「保存到工作区」只接受根目录下的 .txt 文件，文件名最多 80 字。确认后使用已有匹配权限或授予本次新建权限。仅写入当前回复，以 UTF-8 保存，重新读取并逐字节核对。遇到同名文件会停止。清空任务或退出折页不会删除已保存文件。

Register Codex in Collaboration, then preview a draft request. Revise sends only the latest draft and your change request. Each send requires a new confirmation. Save to workspace creates a new UTF-8 text file in the workspace root and verifies it by reading it back. It never replaces a file. Saved files survive clearing the task.

Fold uses the existing local planning and vision pair for its usual workflows. Collaboration is a separate, optional Windows command-line path. The separate review integration remains optional. To use it, register both command lines in Agent center. Preview a short task, confirm sending it to Codex, and grant Draft review from Codex to Cursor in Permissions. Prefer a one-use grant. Check the second preview before sending the task and draft to Cursor. A positive review is an opinion and does not verify execution.

## 客户端 / Clients

- Codex uses the installed Windows desktop package's bundled [non-interactive command](https://developers.openai.com/codex/noninteractive/). Tested CLI 0.180.0-alpha.5.1. Requires an existing login and support for the selected switches. Runs with an ephemeral session, read-only policy, disabled shell, hooks, search, plugins, apps and subagents, ignored user configuration and no saved memory reads.
- Cursor uses the [Windows package specified by Cursor](https://cursor.com/install?win32=true), build 2026.12.23-045d656 for ARM64. Place the contents of dist-package from the verified ZIP in %LOCALAPPDATA%\Fold\Tools\CursorAgent\2026.12.23-045d656. The SHA-256 of the ARM64 ZIP is f4d335aa1919a9da33090b48b824d7c7f1e2be710de1581fc534e35a61f32147. Fold checks a fixed digest of the installed tree before invocation. In this folder, use the bundled node.exe with index.js login and confirm with the vendor. Editor login and CLI login may differ. [Ask mode](https://prod.cursor.com/changelog/cli-jan-16-2026) is used with print, JSON output, sandbox enabled, no force or auto-approval flags, and local tool restrictions. The required checkbox permits the CLI trust switch only for a newly created temporary directory after Fold verifies that it contains only the exact restrictive policy. Cursor may persist trust for this path. A missing or unrecognized client fails closed. No CLI binaries, provider accounts or credentials are distributed in Fold.
- 「已登记」只表示首选方式。检测到文件不代表已登录。登录、计费与远端留存由服务商管理。Cursor 当前仅核验了上述 ARM64 工具包的来源，其他版本需要重新校验。折页不修改系统路径，不使用编辑器内部接口代替命令行。

## 边界 / Boundaries

Fold sends only the displayed prompt over standard input, from a new temporary directory. No Fold transcript, memory, workspace attachment or previous client thread is appended. A client may supply its own identity, system instructions, environment metadata and account settings. Client flags and content filters do not guarantee OS-level isolation. Do not submit private material. No automatic retries or automatic interpretation of responses as commands. One task per Fold session at a time, up to 280 characters for input. Use Clear to start another. Two separate 90-second confirmations bind the prompt, recipient, client path and current registry and permission revisions. Draft review has its own rule and cannot reuse a summary or memory grant. Grant use in the local audit means an authorized handoff, not vendor receipt. A one-use rule is spent before an attempted review even if login or the call fails.

单次授权在尝试复核前消耗。紧急停止和取消会终止本机调用并丢弃迟到的回复，已经提交到服务商的内容无法撤回。未保存的草稿仅在折页内存中保留，退出或清空后不再显示。外部客户端可能另有日志和留存。任何可疑输出都需人工判断。此功能未开放自动修改项目、远程控制、后台批量发送或自动使用共享记忆。
