# 折页 / Fold

**v1.0.0-alpha.20** · Windows 本地测试候选版 · [English](README.md)

折页用本地规划模型与视觉模型协作处理桌面任务。请在独立工作区使用虚构文件，逐次核对授权范围和输出。

核对文件时，如果折页遇到无法理解的句子，会尽量标出原文。清空输入框后点击「编辑原请求」即可选中这一段。部分请求还可点击「本机核对理解」，查看模型识别的文件角色和两段原文依据。这个入口不会改写或执行请求。请核对全部限制后再修改、发送。

折页就绪后，问一句「你能做什么？」就能看到当前模式的用法。核对多份文件时，用成对的引号标明文件名和字段，写明何时可以新建文件、正文应包含什么。可参考[核对示例](docs/PROJECT56.md)。如果出现「本机模型整理」，请对照原话检查来源、字段、条件、新文件和正文，按需改写后自行发送，再单独审批计划。

[从源码构建](docs/BUILD.md) · [离线试用](docs/ALPHA.md) · [安全与反馈](SECURITY.md) · [第三方组件](THIRD_PARTY_NOTICES.md)

[核对多份原件后新建文件](docs/PROJECT56.md)时，如果只差一项信息，折页会提示补充字段名、新文件名、一致条件或正文要求。修改后的草稿由你检查并发送。[持续集成示例](docs/checks.example.yml)默认未启用。第二台 x64 实机的测试结果待回传。

## 本版内容

只说“帮我写一封团队培训邀请邮件”时，可以先拿到带有时间、地点等待填项的草稿。需要保留格式时请明确写出要求，折页会尽量保留模型返回的空格和换行。请核实内容，尤其是长对话中较早的约束和未提供的事实。

新对话中只给出活动和变更的简短中文通知请求，折页可在成稿后单列「撰写依据」。例如只说会议延期时，若模型擅自写了地点不变，折页会换成只包含已知变更的简短通知。带时间、语气、字数等要求或已有上下文时，保留模型原答，请自行核实。

可以先用简短的话描述目标，例如“帮我写一条会议延期通知”。折页会尽量先给草稿，再说明关键假设。需要固定格式时可直接指定。请核对模型给出的事实和格式。

在「智能选择」中，简单的 Excel 分组求和在选好工作簿、指定分组列和求和列后，可以直接审核只读计划。部分[条件新建请求](docs/PROJECT56.md)可省略正文要求。审批前会显示默认值，完成后可按行核对来源。未明确的权限、文件或条件仍需确认。

Windows v1.0.0-alpha.20 预览版支持[项目协作](docs/PROJECT99.md)，可分析 Python 模块依赖、测试跨文件调用并导出 Git 补丁。

- **原件与证据**  [在选择文件时刷新列表](docs/PICKER83.md) · [在同一对话补文件名](docs/MISSING82.md) · [核对两条记录](docs/COMPARE81.md) · [找出两段原文的差异](docs/DIFF80.md) · [核对两段原文](docs/COMPARE79.md) · [核对报告缺少文件名时追问](docs/NAMING78.md) · [多文件核对结果保存为 Markdown 表格](docs/TABLE77.md) · [沿用来源后另存最新核对](docs/REUSE76.md) · [只补充新文件名](docs/RENAME75.md) · [确认单条记录](docs/RECORD74.md) · [重新核验核对报告](docs/REPORTCHECK73.md) · [重新核验已交付的原文](docs/RECHECK72.md) · [补充新文件名](docs/FILENAME71.md) · [配置模型前新建文本文件](docs/LOCAL70.md) · [追问要保存的正文](docs/SUPPLY69.md) · [按给定文字新建文件](docs/TEXT68.md) · [追问保存上轮核对结果](docs/SAVE67.md) · [把核对结果保存为新文件](docs/REPORT66.md) · [逐项核对多份原件](docs/MULTI65.md) · [跨文件原值比较](docs/COMPARE64.md) · [直接点名原件查证](docs/NAMED63.md) · [选定原件后逐项查证](docs/FIELDS62.md) · [单条记录确认与续跑](docs/RECORD60.md) · [多份原件的自然语言查证](docs/LOOKUP58.md) · [多文件提取与逐列溯源](docs/PROJECT56.md)
- **选取文件与追问**  [智能分流与来源确认](docs/ROUTING61.md) · [沿用来源追问](docs/FOLLOWUP59.md) · [工作区附件选择](docs/ATTACHMENTS57.md)
- **任务交付**  [任务理解与交付核验](docs/EXECUTION55.md) · [智能分流与明细复算](docs/ROUTING52.md) · [陌生任务处理](docs/GENERAL49.md)
- **表格与计算**  [表格计算与写入前重放](docs/WORKBOOK53.md) · [跨表与时钟核对](docs/TRANSFER51.md) · [交付核验与表格复算](docs/DELIVERY50.md)
- **对话与观察**  [对话记忆](docs/MEMORY48.md) · [历史对话](docs/HISTORY47.md) · [文件、来源与代码变更](docs/PANELS47.md) · [窗口观察](docs/SCENE46.md)
- **测试与版本**  [分布式评测与版本校验](docs/GRID54.md) · [工作区范围与盲测说明](docs/BLIND40.md) · [精确提取与受控评测](docs/EVALUATION39.md)

[Mac 兼容性预览](docs/MACOS.md) · [Mac 构建说明](docs/MAC_BUILD.md)

v0.37 为 Mac 增加双模型轮换加载、可选的本机接口与兼容性报告。Windows 与 macOS 共用推荐、下载校验、推理参数和接口验证。第 36 版已在 Intel Catalina 上进入主界面。第 37 版仍待 Apple 正式签名、公证与真机复测，任务范围为便笺、访达和文本编辑。本源码的 Windows 构建目标为 v1.0.0-alpha.20。

[运行 22 项本机公测验收](docs/CONFORMANCE.md)

[English](README.md) · [使用说明](src/fold/Deployment/独立版使用说明.md) · [构建说明](docs/BUILD.md) · [隐私与权限](SECURITY.md) · [MIT 许可](LICENSE)

折页是面向 Windows 的本地桌面助手。规划模型理解需求、选择工具和生成步骤，视觉模型根据画面定位控件。折页优先使用软件接口和 Windows 控件，在关键步骤请求授权，并读取结果进行核验。

**v1.0.0-alpha.20 为本地公测候选。** 源码包不含权重、安装包、个人文件和 Python 运行时。请先使用模拟材料验证实际效果。

## 开始使用

**[分架构安装与硬件检测](docs/HARDWARE.md)** · 构建安装包时，按系统类型选择 Fold-Setup-v1.0.0-alpha.20-x64.exe 或 Fold-Setup-v1.0.0-alpha.20-ARM64.exe。Windows 11 ARM64 需支持运行 x64 应用。首次打开后选择「一键下载并启用」，两个模型都通过校验后才保存设置。仍可免模型试用或手动配置。

**[首次试用与问题反馈](docs/ALPHA.md)** · 暂时没有模型也可选「免模型试用」，先离线生成并核验一份示例表格。

1. 按[构建说明](docs/BUILD.md)生成本机安装包。首次打开时，折页按 Windows 显示语言选择简体中文或英文。左下角可切换语言和恢复跟随系统，设置会跨重启保留。
2. 在「模型与资源」选择规划模型和视觉模型。可以沿用 Qwen4 与 Holo3.1，也可以组合其他本机 GGUF 和兼容的本机接口。视觉模型需要匹配的投影文件或图片能力。
3. 点击「检查配置」，确认后「应用并保存」。将一份模拟表格放入工作区，点击「汇总表格」，核对输入和目标文件名后再批准。
4. 桌面任务需要核对应用和窗口全名。避免使用含隐私、输入即提交或会触发交易的界面。发现目标变化请停止。

## 主要能力

- 多步规划、审批、文档汇总、断点恢复和任务调度
- 窗口与视觉操作、示教、技能复用、跨应用组合和适配
- 本地 MCP 工具、独立评测和异常处理
- 模型发现、硬件适配、公开 GGUF 搜索、断点续传与校验
- 黑白控制中心、后台模式、中英文界面与手动覆盖

切换界面语言会保留用户文字、模型回复和文件名。部分固定指令、模板、报告及后端错误仍为中文。第三方软件可能主动改变焦点或提交内容，插件以当前用户身份运行。请查阅[权限边界](SECURITY.md)和[第三方说明](THIRD_PARTY_NOTICES.md)。

## 开发与检查

使用 Windows x64 和 CPython 3.12 x64。在仓库根目录执行以下命令。

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-build.txt
.\.venv\Scripts\python.exe -B scripts\test.py
.\.venv\Scripts\python.exe -B scripts\build.py --out ..\Fold-local
~~~

默认构建只生成经过清单、依赖及测试检查的源码压缩包与摘要。安装器需要另行提供推理引擎和 SDK。可继续阅读[工程结构](docs/ARCHITECTURE.md)和[贡献指南](CONTRIBUTING.md)。
