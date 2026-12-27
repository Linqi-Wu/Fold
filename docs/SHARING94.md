# 共享记忆 · Shared memory

Windows v0.94 结合[权限中心](PERMISSIONS92.md)和[分层记忆](LAYERS93.md)。外部客户端仍未接入。本文中的助手指折页本机受信任的调用方所代表的登记身份。当前版本提供管理界面和本机调用接口，不会登录、发送或把记录自动加入问答。

## 设置与核对

1. 在智能体中心登记助手。打开已保存的普通对话，在「记忆与偏好 → 设置」开启项目层并填写含文字或数字的项目名。默认空项目、临时对话和暂停记忆的对话不可创建共享。
2. 在本对话的文字问答下点「记住」，选择「项目约定」。个人偏好、技能、聊天原文、已排除、失效和单次引用生成的轮次不能直接共享。
3. 在「权限中心」为指定助手添加「读取项目记忆」，目标为完全一致、区分大小写的项目名。此规则允许读取它自己的项目私有记录和单独获准的便签。授权有效期与权限中心一致，单次按一次项目读取计算。试算不消耗权限。
4. 在「共享记忆」选择一条项目便签和一个助手。预览显示实际可见文字。90 秒内确认后才生效，确认前会重新核对项目、接入方式、便签版本与权限。自动遮盖部分电话、邮箱、网址和路径，疑似凭据与指令会被拦截。自动识别有局限，请手工检查，不要录入机密。
5. 「新增记忆与留言」是独立权限。允许助手追加本项目私有记录。只有在同时具有读取权限、且单条共享时另外勾选「允许留言」的情况下，才能向这条便签添加反馈。留言不覆盖原文、不自动转交其他助手，也不进入普通对话。每条最多 16 条留言。
6. 「新建私有记录」由本机用户为一个助手保存，独立于项目共享。每个项目最多 128 条私有记录和 128 条共享。切换助手接入方式或移除登记时，旧私有记录会隔离，重新登记不会自动继承。本机用户仍可查看或确认移除。
7. 撤销单条共享会删除对应留言，保留源便签。撤销读取规则、停止、到期、修改或忘记原便签、暂停源对话、关闭源项目层或移除助手会阻止后续共享读取。恢复后需要重新共享。读取权限撤销后私有记录仍保留，向同一登记身份重新授权可再次读取其私有记录。已读信息无法追回。

「操作记录」显示本工作区最近 100 条管理事件。权限使用与拒绝另记在权限中心。记录只包含时间、事件、助手与本地标识。正文、留言和规则分别随本机历史数据库与配置保存，无额外加密。共享通过对源便签的引用实现。失效引用在访问时检查并清理。请妥善保护整个数据目录，回退使用匹配版本的备份。

**边界**　权限约束折页内的调用，不能限制持有同一系统账户的用户、其他进程或独立运行的客户端。管理界面由本机用户使用，可查看私有记录。调用方必须由可信宿主识别助手和接入方式。助手没有任意 SQL、跨库检索、导出、转授权或直接调用管理命令的入口。此版本没有外部账号认证与真实跨客户端传输。

## English

Windows v0.94 connects [Permissions](PERMISSIONS92.md) to [Memory layers](LAYERS93.md). External accounts remain disconnected. The local settings interface and host-only operations do not send data or add assistant records to chat prompts.

1. Register an agent. Open a saved regular chat, enable the project layer and set a named project in Memory settings. Save a Project note from a text exchange. Default, paused and temporary chats cannot publish notes.
2. Grant Read agent memory for the exact case-sensitive project. This allows one registered agent to retrieve its own project entries and individually confirmed notes. A one-use grant covers one project read. Each link requires a separate preview and confirmation within 90 seconds.
3. Review masked text before confirming. Common contact details, URLs and paths are masked. Suspected credentials and instruction patterns are rejected. Filtering is incomplete. Avoid sensitive data.
4. Add memory and replies is a separate rule. It allows append-only private entries. Feedback also requires the read rule and explicit permission to reply on that particular note. Replies cannot replace the original, enter normal recall or be read by other agents.
5. The local owner may inspect and remove entries. Registration changes retire older private records. Renewing access for the same registration can restore access to its private entries. It never restores a revoked shared link. Revoking a link removes its replies and keeps the original. Expired, edited, paused or excluded sources stop being available. Information already read cannot be recalled.

The local database and settings are not separately encrypted. Protect the Windows account and profile and use matching backups for rollback. These controls govern calls made through Fold. They do not isolate independent programs or system users. The host authenticates the caller before making agent requests. No external authentication or transfer adapter is included.
