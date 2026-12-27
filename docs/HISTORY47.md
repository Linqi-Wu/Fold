# 折页 Windows · 历史对话

在「任务对话」左侧可看到最近和置顶的对话。点击「历史对话」按标题或消息正文搜索，点任一结果重新打开。鼠标悬停或点标题旁的更多按钮可置顶、重命名和删除。删除需要再次确认。

- **保存与恢复**　从此版本开始，文字问答成功后自动保存。对话中提交的工作区任务在生成计划时关联，点击任务可核对结果或继续审批，打开历史不会自动执行任务。旧版未保存的闲聊无法补回。旧任务仍可从「任务记录」打开，接着提问时会关联到对话。独立的示教、调度、插件、编排、窗口观察等页面沿用各自的记录方式。
- **长对话**　每次加载 50 轮，可向前翻页。v0.48 根据当前问题选取最近问答、历史摘录和已确认便签。详见[对话记忆](MEMORY48.md)。工作区任务的执行仍遵守原审批与验证规则。切换已保存对话时，未发送的输入只留在当前进程的内存中。
- **文件和来源**　文件区按对话归集已提及的工作区路径和已完成的输入、输出。预览查看文件当前内容，缺失文件标记为不可用。来源沿用任务执行时保存的读取摘录和引用行。仅提到文件名不会产生来源。
- **代码变更**　对话内查看本地仓库时，保存当时的路径、分支、提交标识、变更文件名和状态。新对话首次发送时可关联当前已打开的仓库。清单受原面板 1,000 项上限约束。默认不保存差异正文。在已保存对话的差异预览中点击「保存差异」并确认，可保存可见部分。恢复历史快照无须访问仓库，只有点击「查看当前」才会重新读取。Git 状态包括其他人和其他程序的改动。
- **隐私**　使用「新对话」旁的盾牌或历史对话中的「临时对话」开始不写入聊天历史的文字问答。离开后不可恢复。普通记录存放于本机数据目录的 LocalData/conversations47.sqlite3，使用 Windows 账户原有的文件权限，没有附加数据库加密。历史库不进入发布包、训练样本或偏好记忆。模型数据处理遵循现有配置。对话中的文件正文、来源和代码面板不会作为额外模型输入自动发送。请勿输入密钥或保存含有密钥的差异。
- **删除范围**　确认后删除该对话及其文件关联和 Git 快照。原工作区文件、Git 仓库、任务记录及任务里的来源仍然保留。

# Fold for Windows · Chat history

Select **Chat history** to search titles and messages. Open a chat to continue, or use the menu beside its title to pin, rename or delete it.

- Successful text turns are saved on this computer. Workspace plans are linked when submitted. Viewing history does not run tasks or grant approvals. Older unsaved messages cannot be recovered. Continue from an older task to link it to a chat. Separate tools such as scheduling and window observation keep their own behavior.
- Load earlier turns in pages of 50. See [Recall](MEMORY48.md) for the v0.48 selection of recent turns, relevant excerpts and confirmed notes. Unsent drafts in saved chats remain in memory only.
- Files show current workspace content. Sources show excerpts from completed reads, including recorded citations where available. Merely naming a file does not count as a read.
- Git snapshots store the local path, branch, commit ID and up to 1,000 change entries. A new chat can use the open repository on first send. Save a visible diff explicitly after checking its contents. **View live** reads the repository again. Changes can come from any application.
- Use the shield beside **New chat** for a temporary text chat. It does not write to chat history. Normal chats use LocalData/conversations47.sqlite3 with normal account permissions and no additional database encryption. History stays out of release archives, training data and preference memory. Model processing follows the selected configuration. The panels do not automatically feed file contents, excerpts or code into model prompts.
- Deleting a chat requires confirmation and removes its links and Git snapshots. The original files, repositories, tasks and task evidence remain.
