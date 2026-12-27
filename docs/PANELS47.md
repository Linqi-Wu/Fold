# 对话侧栏 · Chat panels

在 Windows 版的「任务对话」右上角，选择「文件」「来源」或「代码变更」。再次点击当前入口或按 Esc 收起侧栏。窄窗口中可将鼠标悬停在图标上查看名称。

- **文件** 可搜索工作区列表、预览文件、插入相对路径。当前任务已创建且仍在列表中的文件单独显示。沿用工作区前 100 个条目及其格式限制，预览最长 12,000 字符。HTML 仅显示文本。选择文件或预览不会发送消息。使用「自主任务」等支持读文件的模式执行任务。
- **来源** 根据当前任务中已完成的读取步骤，展示当时保存的材料摘录，每项最多 1,200 字符。只有分析步骤明确记录了对应行号，才显示「已引用」。文件后来发生变化时，预览与来源可能不同。普通文字对话没有工具读取记录。此面板不保存对话或窗口画面。
- **代码变更** 粘贴可信本地 Git 仓库的根目录并选择「查看」。留空时尝试工作区。需本机可用的 Git。支持含 .git 文件夹的普通仓库，显示最多 1,000 项变更、最近 12 次提交及其差异。只显示整个仓库的状态，无法据此判断改动者。不会暂存、提交、推送或调用模型。切换任务时清空仓库选择。查看时忽略子模块，禁用外部差异程序和全局配置，遇到仓库自定义清理过滤器会停止读取。大文件差异会截断。

# Windows

Use **Files**, **Sources** or **Code changes** in the top right of Chat. Click the same button or press Escape to close the panel. Hover over icons for labels in compact windows.

- **Files** searches supported files in the first 100 workspace entries. Outputs of the selected task are grouped first when still present. Preview up to 12,000 characters or insert a path without sending it. HTML displays as text. Use a file-capable mode such as Autonomous to read files.
- **Sources** shows excerpts of up to 1,200 characters from completed task reads. Cited rows require an explicit reference recorded during analysis. A live file can differ from an earlier excerpt. Local chat has no tool reads. The panel does not save chats or screen captures.
- **Code changes** accepts a trusted local Git root with a .git directory. Leave blank to check the workspace. Requires Git. Inspect up to 1,000 changes and 12 recent commits. Changes can belong to anyone. The panel never stages, commits, pushes or sends content to a model. Switching tasks clears the selection. Submodules and global configuration are ignored. External diff helpers are disabled and repositories with custom clean filters are refused. Large diffs may be truncated.
