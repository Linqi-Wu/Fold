# 折页 v0.48 · 对话记忆

Windows 日用版和独立版共用任务执行、审批、保存前检查、模型管理、观察、问答和对话面板。两者保留各自的启动方式、模型和数据目录。运行 `python scripts/check_core48.py <程序目录>` 可按安装清单逐字节比对运行文件与两个内置插件。

## 使用

- 在「任务对话」选择「本地问答」。点击右上角灯泡「对话记忆」，可以看首条消息、最近约定的摘录和最近一次回答的历史来源。每条回答下方的「查看上下文」列出仍可查看的历史来源。它不能证明模型采用了哪一条。旧版回答没有追溯记录。
- 默认按本对话最近六轮、当前关键词、已确认的便签和可用上下文选择材料。回顾时可纳入更早的原话和旧答复。使用中英文词片段匹配、稀有词加权、修订信号与摘录。指代不明确、同名事项和省略过多时仍可能出错。摘要是原文节选，重要约定请手动确认。
- 用「记住」把一轮的要点整理成一条短便签。默认仅本对话使用。项目约定与个人偏好允许本工作区的其他普通对话使用这条便签。选择「修正」替换旧值。「忘记」移除便签并排除该轮。已排除的原文可在原对话中恢复。重复名称请直接修正现有便签。
- 「引用其他对话一次」只检索本工作区中你发过的普通消息，确认后仅提供所选原话给下一次文字问答，五分钟内有效。回答可能复述原话并留在目标对话，后续不会自动带入这轮。删除原对话不会擦除已在其他对话保存的文字。
- 「暂停记忆」会停止将普通聊天历史送入模型，并暂停来自此对话的便签共享。普通对话仍保存，恢复后可重新用于回看。临时聊天与历史和便签隔离。自动过滤部分疑似敏感文字，不能识别全部隐私，请勿输入机密。
- 记忆只供问答使用。聊天不会授权操作，不会读取 Git 正文、任务记录或截图作为额外记忆，也不会训练模型。智能选择可能将请求识别为工作区任务，纯聊天请选择本地问答。

## 本地存储与兼容

原有 LocalData/conversations47.sqlite3 保留原表，新增关联、停用、排除和便签表。原文、便签与本地历史没有额外加密。停用、忘记和排除控制后续使用，不会改写已经保存的聊天文字。删除对话会清除相应便签和对话关联，保留任务与文件。

升级前可在正常退出后备份整个数据目录至受保护的位置。日用版使用原目录。独立版并行安装，数据互不迁移。不要把正在打开的数据库复制给另一个安装目录，路径与工作区绑定。若要回退，请关闭所有折页进程，保留当前数据副本，使用原程序、原数据目录及匹配的备份。v0.47 不识别排除或暂停，回退后应避免继续含敏感内容的旧对话。

## Fold v0.48 · Recall

In Local chat, open the lightbulb for highlights and sources. Recent pairs, relevant older passages and confirmed notes share a limited budget. View context shows original sources, possibly longer than the actual excerpts. It does not establish which sources influenced an answer.

Remember defaults to the current chat. Project and preference notes are shared in the same workspace only after confirmation. Edit replaces a note. Forget drops it and excludes the source turn. You can restore excluded turns. A one-time quote is selected explicitly from your messages in another chat, expires after five minutes and applies to one text answer. Replies can repeat a quote and remain in the destination transcript. Pause stops recall and outgoing sharing without turning off history. Temporary chat bypasses saved memory. Filtering is incomplete. Keep sensitive information out of chats.

Only the text answer path uses recall. No task authority, file contents, repository diffs, screen frames or training records are imported. The local database has no extra encryption. New tables extend the old schema. Close Fold before backup or rollback and protect backups. Older releases do not enforce the new exclusions. Windows editions have separate user data. Run `python scripts/check_core48.py <application-directory>` to verify the shared payload.
