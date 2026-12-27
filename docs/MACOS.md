# 折页 · Mac 第 37 阶段 / Fold for Mac

## 安装与首次使用

1. 先退出旧版折页。检查收到的磁盘映像名称和 SHA-256。带有 Unnotarized 的文件是未使用 Apple Developer ID 签名、未获公证的内部测试版。校验码只能帮助核对文件是否相同。系统若阻止打开，请记录提示并停止，不要关闭系统保护。
2. 打开镜像，把折页拖到 Applications（应用程序）。如遇同名应用请取消替换。弹出镜像后从“应用程序”打开副本。内测版名称为“折页 37 内测”。与上一版共用模型和便笺目录，请勿同时运行。
3. 检查设备信息和推荐组合。点击“下载并启动”才会从 Hugging Face 获取公开模型。首次启动校验文件，验证规划工具调用与视觉定位。CPU 推理可能需要等待。下载可以停止并续传。完整性校验失败时停止使用该组文件。
4. 试填“请写一条明天九点开会的简短中文提醒”。生成草稿，检查完整正文，点击“检查预览”。视觉模型只看应用生成的预览卡片。定位通过后点击“确认新建”。同名文件不会覆盖。
5. 回读成功后可在访达中显示文件或用文本编辑打开。仅手动核对文本编辑内容需要辅助功能授权。退出折页会关闭它启动的模型。文件在 ~/Library/Application Support/Fold 下，Notes 为便笺，Models 与 Downloads30 为模型和进度。
6. 如需反馈，请展开“查看兼容性报告”。仅手动分享设备摘要、步骤和错误码。不要提交序列号、个人文档、完整文件路径、密钥或整屏照片。

## 硬件和模型

- Intel 版目标为 macOS 10.15 及以上且支持 AVX2。Apple 芯片版目标为 macOS 11 及以上。尚未完成第 37 版的真机验收。
- 低内存模式让规划和视觉模型轮换运行。建议至少 8 GiB 总内存、检测时可用内存至少 4.50 GiB。每次加载前再次检测，低于门槛时可释放部分资源后重试。Qwen2.5 1.5B Q4 和 Qwen3-VL 2B Q4 含 Q8 投影，共约 2.67 GB，两个角色各 2,048 上下文。
- 资源充足时保留常驻双模型。典型 CPU 组合为 Qwen2.5 1.5B Q4 和 Holo3.1 4B Q5 含投影，共约 5.30 GB，两个角色各 4,096 上下文。已有完整权重可复用。两种模式都需在剩余下载量之外保留至少 1 GiB 磁盘空间。内存数字仅为估算，可能随其他应用和系统缓存变化。
- 也可以连接两个支持 OpenAI 兼容接口的现有本机服务。仅允许 localhost 和 127.0.0.1 的无密钥接口。只选择本人信任的本机服务，外部服务的网络行为由其自身配置决定。折页不保存本次配置，断开连接不关闭外部进程。
- 目前支持便笺任务，Windows 的完整桌面技能尚未全部移植。

## English

Quit older copies before launching. Files marked Unnotarized are internal builds without Developer ID signing or Apple notarization. A matching SHA-256 verifies file equality only. If macOS blocks launch, stop and keep system protections enabled. Drag the app to Applications without replacing an existing copy, eject the image and open the installed copy.

Targets are Intel with AVX2 on macOS 10.15+ and Apple silicon on macOS 11+. Hardware testing of build 37 is pending. Choose Download and start to fetch the recommended public models from Hugging Face. Downloads resume and all weights are verified. Reserve at least 1 GiB beyond the remaining download. Serial mode uses Qwen2.5 1.5B and Qwen3-VL 2B with 2,048 tokens per role. It downloads about 2.67 GB and checks for at least 8 GiB installed and 4.50 GiB available before loading. The typical resident CPU pair uses Qwen2.5 1.5B and Holo3.1 4B, about 5.30 GB and 4,096 tokens per role. Alternatively, attach trusted keyless loopback APIs. Check how those services handle data. Disconnect leaves their processes running.

Draft a meeting reminder, review the complete text, check the preview, then confirm creation. Only the rendered card is sent to the vision role. Verify readback and optionally try Finder or TextEdit. Accessibility is optional for comparing TextEdit contents. Data is stored in ~/Library/Application Support/Fold. This preview is limited to notes. Use the Compatibility report to share redacted feedback manually. No automatic reporting.
