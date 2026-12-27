# 项目协作 · Windows v0.99 发布候选版

## 从一个小项目开始

1. 打开「代码协作 → 试用跨目录示例」。折页新建三个虚构文件。项目概览列出结账模块对价格模块的依赖，以及可能受影响的收据模块。也可选择本机小型 Python 项目根目录。本地分析无需登录。
2. 勾选 2 到 4 个文件，每个文件用测试指定一个独立命名的顶层函数。示例默认选中两个目标，保留收据文件不变。若要请求提议，先在「协作台」登记 Codex 命令行。
3. 检查单项和联合用例。示例中的 payable 调用 subtotal，可直接使用 `payable(7, 3, 5) == 16`。每条联合测试至少涉及两个函数，经过的每条选定调用关系必须实际执行。循环依赖、导入别名、动态导入和模块属性调用不支持联测。每个目标 1 到 12 条单项，另加 1 到 6 条联合用例。
4. 检查完整发送预览。仅将修改要求、选定函数文本和必要的调用关系发给 Codex。注释和字符串也属于函数内容，发送前检查敏感信息。不会自动附加本地目录、其他模块、测试、对话或 Git 记录。可能消耗订阅额度。
5. 逐文件审阅提议，运行本地对照测试。全部提议用例通过后，可确认导出 Git 补丁到工作区，或另行确认覆盖选中的文件。导出不改项目，补丁包含相对路径、差异和相邻代码。请在分享前自行审查。应用与回退规则见同目录 PROJECT96.md。

## 范围和边界

- 只解析本地固定磁盘中的 UTF-8 Python 文件。项目最多 64 个 Python 文件、共 2 MiB、1,200 个目录项，深入六层子目录。单文件最大 128 KiB。隐藏项、链接、部分构建与依赖目录、内嵌仓库和不可解析文件不参与完整分析。
- 依赖视图根据静态导入估计下游影响，不保证覆盖运行时行为。跨文件执行仅支持选定目标间无别名的顶层直接导入，如 `from prices.base import subtotal`。只在受限进程中组合经检查的函数，不导入或运行项目。单次 Codex 回复上限 3,200 字符。测试覆盖范围由用例决定。
- 仅读取所选根目录下的标准 Git 索引。支持常规 SHA-1 索引 v2/v3，最大 4 MiB，最多 30,000 条。以原始字节与暂存区比较，换行和过滤规则可能造成差异。索引外可能包括被忽略的文件。无法解析时明确显示未知，不推断干净状态。不会自动执行 Git、暂存、提交或推送。
- 发送、测试及写入前会重新核对扫描范围内的 Python 文件与索引。发生变化时，关闭任务重新选择。补丁以选择时的本地文件为基础，不一定等同于最近提交。多文件写入逐个核验，不能保证整个操作的原子性。避免同时编辑并保留独立备份。

## Project collaboration · Windows v0.99 release candidate

Open Code changes and try the sample project or select a local Python project. Inspect resolved imports, downstream modules and staged byte comparisons. Select 2–4 files with distinct top-level functions. Configure individual and combined examples. Direct unaliased imports between selected functions are supported. Each combined example must exercise every required dependency of the functions it calls. The worker never imports the project.

Register Codex in Collaboration before requesting changes. Review the exact outbound functions, instructions and call relationships, including comments and strings. Review diffs and run the comparisons locally. Once all proposed examples pass, confirm patch export to the Fold workspace or separately approve replacing the selected files. Patches contain relative paths and context lines. The app never stages, commits or pushes.

The scan is limited to six subdirectory levels, 64 Python files, 128 KiB each, 2 MiB combined and 1,200 entries. Hidden, linked, nested repository and dependency folders may be skipped. Static analysis is incomplete. Regular SHA-1 Git indexes v2/v3 are compared to raw file bytes, not HEAD. Unavailable status does not imply a clean tree. Reopen the project if scanned files or its index change. Avoid simultaneous edits. Keep an independent backup.
