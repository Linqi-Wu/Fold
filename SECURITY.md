# Privacy, permissions and reporting / 隐私与权限

Use local test documents and a separate installation while evaluating Fold. Review the exact plan and target before approval. Do not authorize an unfamiliar app or a form that submits on input. Window contents can appear in model requests. A loopback service or plugin can forward information beyond the computer under its own configuration. The MCP permission UI does not sandbox plugin code.

Workspace files, local history, skills, preferences, checkpoints, browser profiles, model downloads and logs can contain private data. Keep the entire Data directory outside the repository. Use role-specific environment variables for local API credentials. Do not include actual keys, signed download URLs, screenshots, private documents or unredacted logs in issues.

Report sensitive problems privately to the repository owner using an available private reporting channel. If one is unavailable, ask for a contact method without disclosing details publicly. Include the affected version, expected behavior and minimal synthetic reproduction. No public reporting address is configured in this local candidate.

请使用独立目录和模拟文件进行评估。授权前核对窗口、计划及操作范围，避开输入即提交的应用。截图可能包含隐私。本机接口和插件可按自身配置访问外部网络，工具授权界面不能隔离插件进程。

不要提交 Data、模型、日志、截图、下载签名链接和密钥。报告敏感问题时请私下联系仓库维护者，提供版本、预期行为和合成复现材料。尚无私密渠道时，只询问联系方式。


## Local chat history / 本地对话

Regular Windows chats, linked paths, Git metadata and explicitly saved diffs use an unencrypted local SQLite file. Protect the data directory. Temporary chats are excluded from this history. Deleting a chat leaves its tasks and task evidence intact. See [chat history](docs/HISTORY47.md).

Windows 普通对话、关联路径、Git 清单和明确保存的差异写入未额外加密的本地 SQLite 文件。请妥善保护数据目录。临时对话不写入此历史，删除对话保留原任务与任务证据。参见[历史对话](docs/HISTORY47.md)。


v0.48 · [对话记忆与隐私 / Recall and privacy](docs/MEMORY48.md)
