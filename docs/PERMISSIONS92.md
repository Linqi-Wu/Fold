# 权限中心 · Permissions

## Windows v0.92

在「智能体中心」添加助手并选择接入方式。打开「权限中心」，选择「新建规则」，逐项核对发起助手、操作、目标与期限。核对页 90 秒内有效，确认后才生效。用「试算权限」检查单个目标，试算只匹配规则，不消耗授权。试算通过不代表已连接或操作成功。

- 默认拒绝。最多 64 条规则。同一助手和操作下，重叠目标须先撤销旧规则。修改接入方式或移除助手会撤销该助手发出和接收的相关规则。授权不可转授。
- 「仅一次」在实际操作开始前消耗，操作失败也不退还。15 分钟、1 小时和单次授权均随当前进程结束而失效。「直至撤销」会保存在本机。
- 文件限当前工作区内的 UTF-8 文本，最多 1 MiB。可指定 TXT、MD、CSV 或 JSON 文件，或以 / 结尾的目录。目录授权只覆盖直接子文件。新建不能覆盖。拒绝上级路径、链接和设备名。请使用专属工作区。
- 应用只支持记事本和资源管理器的状态范围。HTTPS 仅匹配精确域名。共享只匹配指定接收助手，实际发送还需要本次确认，反向共享需要单独授权。
- 标题栏的停止按钮会阻止折页启动新任务，清空跨助手授权并请求当前任务在可暂停处停止。已执行的步骤无法撤回，外部程序不会被关闭。停止状态随重启保留。在权限中心确认解除后，需要重新授权，已到期的定时任务可能继续。停止期间仍可查看本机状态。
- 本机 LocalData/permissions92.json 存储长期规则及其目标、停止状态和最近 100 条操作记录。记录只含时间、助手、操作、事件与规则号。存储异常时暂停执行，请检查目录权限和文件完整性后重新读取。

**范围**　沿用本地规划模型与视觉模型。外部助手的接入方式仍是登记偏好。此版本提供权限管理、规则试算和供可信宿主调用的文件执行接口。未接通外部账号，应用、联网、共享没有实际执行适配器。界面不能直接调用执行接口。此页仅管理折页代理的跨助手请求，无法限制独立运行的软件、本机账户或其他进程。原有本地任务继续走各自的审批。请勿让其他进程同时改写配置或工作区。

## English

Add an agent and select its preferred connection in Agent center. Open Permissions, select New rule, review the caller, action, target and lifetime, then confirm within 90 seconds. Check access evaluates a target without contacting it or consuming a grant. A match does not establish connectivity or guarantee execution.

- Requests are denied by default. Up to 64 rules are allowed. Revoke overlapping scopes first. Changing a connection preference or removing an agent revokes its inbound and outbound rules. Grants do not transfer.
- A single use is consumed before execution, including failed attempts. One-use, 15-minute and one-hour rules end when Fold exits. Until revoked persists locally.
- Limit file access to a dedicated workspace. Allow UTF-8 TXT, MD, CSV and JSON files up to 1 MiB. A trailing slash covers immediate files only. Creation never replaces a file. Parent traversal, links and device names are rejected.
- App status scopes cover Notepad and File Explorer. HTTPS rules match one exact hostname. Sharing requires a named recipient, a directional rule and separate approval for each send.
- Emergency stop blocks new Fold tasks, clears grants and requests a pause at supported checkpoints. It cannot undo completed steps or close other programs. The stop persists across restarts. Lifting it requires confirmation. Cleared grants stay revoked. Due scheduled work may resume.
- LocalData/permissions92.json holds persistent rules including their targets, stop state and the latest 100 events. Each event contains only time, caller, action, event and rule number. A storage fault pauses execution. Check permissions and file integrity before reloading.

The local planner and vision pair remain unchanged. External accounts are disconnected. Only trusted host code can invoke the file executor. The interface can manage rules and check access. App, web and sharing adapters are absent. These rules cover cross-agent requests routed through Fold only. They cannot control independent software, the local account or other processes. Existing local workflows retain their own approvals. Keep other writers away from the profile and workspace.
