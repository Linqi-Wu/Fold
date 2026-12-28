# Privacy, permissions and reporting / 隐私、权限与反馈

## Report privately / 私下报告

For unexpected access, a write without approval, or exposure of private content, stop the task and preserve the original evidence locally. Use the repository’s private vulnerability reporting option **if available**. Otherwise ask the owner for a private contact method without posting details. Never attach raw logs or a real workspace to a public issue.

如发生意外读取、未经批准的写入或隐私泄露，请停止任务，在本机保留原始证据。若仓库提供私密漏洞报告入口，请通过该入口联系。没有入口时，公开留言只询问私下联系方式，切勿附上漏洞细节、日志或工作区。

In private, give the Fold version, OS and architecture, model mode, exact permission granted, expected and observed actions, and a minimal synthetic reproduction. Redact usernames, paths, screenshots, tokens, signed URLs, prompts and document contents. Report ordinary bugs using [the Alpha template](.github/ISSUE_TEMPLATE/alpha.md).

私下说明版本、系统及架构、模型模式、授权范围、预期与实际行为，并用虚构文件复现。删去用户名、路径、截图、密钥、签名链接、真实提示词和文档内容。普通问题可用 [Alpha 反馈模板](.github/ISSUE_TEMPLATE/alpha.md)。

## What can leave the machine? / 哪些内容可能离开电脑？

- **Models / 模型** — Requests may include window contents. Check both role configurations. A local endpoint can forward requests elsewhere. Keep API credentials in role-specific environment variables. 模型输入可能包含窗口内容。分别检查规划和视觉服务，本机接口也可能转发请求。接口密钥只放入对应角色的环境变量。
- **Plugins / 插件** — MCP tool permissions do not isolate plugin code. Run only trusted plugins. MCP 工具授权不能隔离插件进程。只运行可信插件。
- **Code collaboration / 代码协作** — Review the full outgoing preview before requesting an external proposal. Selected functions include comments and strings. Dependency relationships may also be sent. Patch exports can contain surrounding source. 外发前检查预览，所选函数包含注释和字符串，也可能发出调用关系。分享补丁前检查相邻代码。见 [PROJECT99](docs/PROJECT99.md)。

## Before approval / 批准前

Use a separate installation with synthetic files. Check the proposed action, exact targets and expiration. Avoid apps that submit on typing. A read-only comparison does not grant creation rights. Code collaboration can replace selected sources after separate confirmation. Keep backups. See [permissions](docs/PERMISSIONS92.md) and [code changes](docs/PROJECT96.md).

用独立安装目录和虚构文件试用。核对动作、目标和有效期，避开输入即提交的应用。只读核对不会授予新建权限。代码协作可经单独确认替换选定源码，请先备份。

## Local history / 本地记录

Windows stores ordinary chats, linked paths, Git metadata and explicitly saved diffs in an unencrypted local SQLite file. Temporary chats stay out of this history. Deleting a chat leaves tasks and their evidence intact. Protect the entire `Data` directory. Keep it, browser profiles, downloaded models, logs, memory, checkpoints and workspace files outside the repository.

Windows 普通对话、关联路径、Git 清单和明确保存的差异保存在未额外加密的本机 SQLite 文件中。临时对话不写入此历史，删除对话仍保留任务和证据。请保护整个 `Data` 目录，勿将它、浏览器配置、模型、日志、记忆、检查点或工作区提交到仓库。见[历史对话](docs/HISTORY47.md)和[记忆与隐私](docs/MEMORY48.md)。
