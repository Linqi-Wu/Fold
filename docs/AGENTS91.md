# 智能体中心 / Agent center

Windows v0.91

从侧栏「工作台 → 智能体中心」进入，也可按 Ctrl + K 搜索。首次使用无需下载模型。

1. **本地双模型** 展示规划和视觉两种角色及运行状态。选择「模型与资源」修改模型配置。接入偏好不会改变这两个角色。
2. **检测本机** 只读取支持的安装元数据。参见[检测范围](AGENTS90.md)。ChatGPT 与 Codex 共用桌面端时，按一个客户端计数。未发现本地应用也可先添加偏好。Dot 的账号状态需要另行核实。
3. **添加** 在列表里选择助手，查看用途，保存首选方式。可选项只描述将来希望如何连接，不能证明对应客户端已安装、支持该方式或已登录。
4. **已添加** 只查看已保存的助手。「管理」可修改偏好或选择「从列表移除」。确认后只移除折页的记录，不影响其他软件或账号。
5. **授权** 本版没有对外连接或任务分派入口。所有外部助手的折页权限均为空。此页不控制其他应用在系统中原有的权限。

偏好文件位于当前配置的 LocalData/agents91.json，只保存产品标识、接入方式和版本字段。每次启动都需重新检测当前安装信息。页面刷新只读取折页已保存的偏好和本次会话最近的检测结果。文件损坏、权限不足或列表已变化时，操作会暂停。请刷新并核对后再操作。

## English

Open **Workspace → Agent center** or press Ctrl + K to search for the page. No model download is required. The two local model cards show the existing planner and vision roles. Use **Models & resources** to edit them.

Select **Scan this PC** to check installed metadata within the [supported scope](AGENTS90.md). Shared desktop hosts count once. **Add** stores a preferred connection for a future integration. A preference does not confirm availability, grant access or start an app. **Added** filters the list. Choose **Manage** to edit a preference or confirm its removal. The external app and its account remain unchanged.

Only identifiers, preferred methods and format/revision fields persist in LocalData/agents91.json. Discovery results stay in memory. Reload after a conflict. An invalid file is preserved. Fold grants no external capabilities in this version and does not govern other apps' existing OS permissions.
