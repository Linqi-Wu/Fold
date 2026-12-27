# 分层记忆 · Memory layers

Windows v0.93 在原有[对话记忆](MEMORY48.md)上新增五层开关、命名项目、便签有效期和本机预览。打开已保存的普通对话，在右上角「对话记忆」或侧栏「记忆与偏好」查看五层记录。每段对话单独保存设置。初次使用时各层默认开启，空项目名表示默认项目。

| 层 | 候选内容 | 范围 |
|---|---|---|
| 工作记忆 | 最近六轮符合条件的文字问答和仅本对话便签 | 当前对话 |
| 情景记忆 | 更早的匹配原话、回答、回顾要点和手动单次引用 | 自动检索限本对话。一次引用限同项目 |
| 项目记忆 | 手动确认的项目约定 | 同工作区、同项目名 |
| 长期偏好 | 手动确认的问答偏好 | 同工作区，包括不同项目 |
| 技能记忆 | 手动确认的步骤和经验，问题匹配名称关键词时纳入候选 | 同工作区、同项目名，只提供文字参考 |

## 操作

1. 先选择一段普通对话，进入「设置」填写项目名。名称区分大小写。旧对话和新建对话最初都在默认项目，未命名项目沿用原有共享范围。不同项目请分别新建对话。不要在默认项目里保存仅适合特定项目的便签。项目分组不能隔离同一设备上的不同用户。
2. 在文字问答下点「记住」。选择范围和有效期，可设 1 小时、1 天、7 天、30 天或直至忘记。编辑默认保留原到期时间。要保存技能经验，请用有区分度的中英文关键词命名，例如「发票核对」，把步骤写在内容中。名称需要至少一个长度不小于二的有效词片段。经验不会创建或运行可执行技能。
3. 「预览引用」按 4,096 上下文在本机估算候选，不请求模型，不保存示例问题，也不消费单次引用。候选数不代表实际注入数量。实际索引依赖问题、上下文预算和可用来源。通过回答下方「查看上下文」追溯来源。
4. 单层关闭会停止该层在当前对话中的回看和便签共享。停用、切换项目、遗忘或纠正后，已依赖失效内容的答复不再自动回看。原始聊天保留。便签到期在下一次访问记忆时处理，排除源轮次，并移除便签，不会抹掉历史文字。已经保存的文字仍可能包含复述。若当前对话拥有项目或技能便签，请先忘记它们或另开对话，避免将已有便签自动转入新项目。
5. 临时对话不读取或保存这些记忆。任务偏好与可执行技能仍由原模块管理。记忆只进入文字问答，不会授权、执行任务、共享给外部助手或训练模型。若问答模型配置了远端接口，被引用的材料也会随问答请求发送给该接口。

记录存放在 LocalData/conversations47.sqlite3，新增 layers93、deadlines93 两张表与索引，无额外加密。请勿保存敏感信息。升级前关闭应用并备份数据。旧版本不理解项目和期限，回退时使用对应版本的备份，勿让旧程序直接使用新数据。

## English

Windows v0.93 adds per-chat controls to [Recall](MEMORY48.md). Open a saved regular chat and choose Recall or Memory. Settings apply to the current chat. All five layers start enabled.

- Working memory uses the six latest eligible text exchanges and chat notes. Episodic memory searches older exchanges and permits explicit one-time quotes within the same project.
- Project notes and text-only skill notes are available to chats in the same workspace and case-sensitive project. A skill needs a matching name keyword of at least two characters. Skills are not run. Preferences are shared across projects in the workspace.
- Existing and new chats start in the default project. Use a separate chat per project and set its name before saving project notes. Forget owned project and skill notes before moving a chat, or start another one. Project names are organizational boundaries, not system access controls.
- Use Remember under a text answer. Choose an hour, a day, seven days, thirty days or until forgotten. Editing keeps the current deadline by default. Expiry is checked on the next memory access. It removes the note and excludes its source from recall. Dependent answers stop being reused when a source is invalidated. Saved transcripts remain searchable and may contain quoted information.
- Preview recall estimates selection locally with a 4,096 context. No model calls or saved sample questions. One-time quotes are excluded. See View context under an answer for actual references. Selection depends on relevance and the available budget.
- Temporary chats bypass saved recall. Memory never authorizes actions, trains models or connects other assistants. Selected references are part of text chat requests, including when a remote provider is configured.

Storage uses additive tables in LocalData/conversations47.sqlite3 without extra encryption. Avoid sensitive content. Back up the profile while Fold is closed. Older versions do not enforce these settings. Use matching backups for rollback.
