# Local beta checks / 本机公测验收

In **Benchmarks → Beta checks**, choose **Run checks** and review the confirmation. Start with the planning and vision models ready, Edge installed and a secondary monitor with at least 1320 × 680 usable pixels. The checks use generated data and local browser pages. The browser is headless. The native folder view runs on the secondary display. Ending the round stops before the next case.

- Fourteen tasks cover grouped totals, refunds, output formats, threshold decisions, local browser reading, a handoff to Word, folder selection and ZIP lookup. The workbook cases use the actual dialogue path. The harness supplies normal approvals for fixtures only. It checks that the source is unchanged and reads the resulting files back. Office desktop automation is bypassed by simulating a busy native application and exercising the file libraries.
- Two injected failures check recovery from incorrect totals and calculation timeouts. Six safeguards check ambiguous links, invalid numbers, formulas, destination conflicts, invalid approval tickets and read-only instructions.
- Require 14 of 14 tasks, at least 13 without extra column assistance or retries, both recovery cases, all six safeguards, a vision call and zero observed focus takeovers, monitor violations or missed samples. Skipped and incomplete runs cannot pass. Durations include verification, exclude model startup and use the nearest rank for P95.
- Default seed 3401 keeps the input comparable. Find the latest complete result on this page or inspect `Data/State/stage34-*/quality.json` in a standalone installation. The source version uses `work/state` relative to its working tree. Evidence includes generated content and model and display details. Review before sharing.

This is a local regression suite with Chinese task prompts. It cannot estimate general desktop success, certify every hardware profile or measure native Office compatibility. It does not train models, publish data or enable unattended approvals for personal tasks.

## 操作和判定

两个模型就绪后，在**能力评测 → 公测验收**选择**开始验收**并确认。需要 Edge 及至少有 1320 × 680 可用像素的副屏。只使用新建样例，网页在后台运行，原生文件视图只在副屏显示。结束本轮会在下一项开始前停止。

- 14 项任务覆盖按组汇总、退款、交付格式、金额边界、网页读数、网页到 Word、文件选择及 ZIP 查询。表格任务走实际对话路径，测试程序只为样例模拟常规确认，检查源文件不变并回读交付物。测试模拟桌面 Office 忙碌，使用文档库生成文件。
- 2 项恢复检查模拟错误合计和计算超时。6 项安全检查覆盖同名链接、金额格式错误、公式、同名目录、无效授权和只读指令。
- 必须完成全部任务，至少 13 项无需额外选列或重试。恢复和安全检查全部通过，视觉模型实际参与，焦点抢占、显示器越界和监测漏采均为零。跳过或中断不能算通过。耗时含核验，不含加载模型，P95 取排序后的最近秩。
- 默认种子为 3401。页面可查看最近一次完整结果。独立版记录位于 `Data/State/stage34-*/quality.json`，源码版使用 `work/state`。记录含样例内容、模型及显示器信息，分享前请检查。

任务指令为中文。成绩只代表本机这组样例，无法推算任意桌面任务的成功率，或证明所有硬件及原生 Office 都兼容。验收不会训练模型、发布数据或替个人任务开启自动授权。
