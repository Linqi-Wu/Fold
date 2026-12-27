# 本机智能体 / Local agents

Windows v0.90 · 在「模型与资源」或入门指南第一步选择「发现智能体」。折页收到点击后才进行一次只读检测。安装、升级或卸载客户端后，可点「重新检测」。没有配置双模型也可使用。

- **发现客户端** 表示在检查范围内找到了匹配的安装信息。ChatGPT 与 Codex 共用桌面端时，列表保留两个名称，客户端计数只增加一次。
- **云端服务** 表示无法用本机文件判断账号是否已开通。Dot 属于此类。
- **常用位置未发现** 可能是自定义路径、仅有网页、不同产品版本或命令行安装。**无法确认** 表示部分位置不可访问或产品信息不匹配。

本次会话内只显示产品和版本，以及 Codex 命令行检测结果和登记状态。可直接进入协作台或智能体中心。刷新不会执行登录、授权或调用。日常规划和视觉角色仍使用原有本地模型。

## Windows discovery scope

Choose **Find agents** under **Models & resources** or on the first setup step. **Rescan** replaces the in-memory inventory. A detected package supplies display metadata only. The scan never launches a client, looks up credentials, sends prompts or changes permissions.

Fold checks specific current-user Windows package families for ChatGPT and Codex, then checks Codex CLI availability and the saved registration preference. It looks for Cursor, Grok and Grok Build in fixed local user and system installation directories, plus a local Grok executable in the user profile's .local/bin directory. Desktop candidates must have matching version metadata. It does not search PATH, network drives, browsers, custom folders or WSL. A missing match does not establish absence. A file version field does not establish publisher authenticity. The registry cannot be used to run a client.

## Integration notes

- [Windows package lookup](https://learn.microsoft.com/en-us/windows/win32/api/appmodel/nf-appmodel-getpackagesbypackagefamily) supports targeted queries for the current user.
- [ChatGPT and Codex](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan) share a desktop experience. [Codex App Server](https://developers.openai.com/codex/app-server/) is a separate candidate for future integration.
- [Dot](https://help.openai.com/en/articles/20001530-getting-started-with-your-dot) uses a cloud computer. A local desktop app does not establish that a dot is provisioned.
- [Cursor CLI](https://cursor.com/blog/cli) and [Grok scripting](https://docs.grok.com/build/cli/headless-scripting) describe automation entry points. [Grok API access](https://docs.x.ai/developers/quickstart) requires separate setup. No interface, subscription, API or billing access is tested by this inventory.
