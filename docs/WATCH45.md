# 窗口观察 / Watch window

在 Windows 版折页输入「帮我持续观察我正在玩的文明 6 并给出建议」，或在对话框选择「窗口观察」。核对标题、应用和进程编号，写下关注点，再点「开始观察」。如果同一程序有多个同名窗口且无法区分，请先取消。窗口列表在本机生成，选择两分钟后失效。默认每 12 秒取一帧，可选每 5 秒。Windows 可能短暂显示系统捕获边框。

- 确认前不取画。仅读取选定的可见窗口，窗口被遮住时仍可能读取。窗口内可能出现私人内容，请勿选择含敏感信息的窗口。切换到其他页面、标签或文档前先暂停，同一窗口内的内容可能改变而标题不变。
- 使用折页托管的本机双模型，规划模型也需要支持图像。接口模式、串行换载和纯文本规划模型不可用。没有全屏回退。首次和画面明显变化时生成建议，模型空闲时才会分析，两次分析的启动间隔至少为 18 秒或两个取画间隔。显示的是取画时间，模型可能读错信息或落后于当前画面。
- 观察模块不点击、不输入、不自动执行建议。不会向其他设备发送画面。只在内存中短暂保留画面和最近的建议。暂停会停止新的取画，已送入本机模型的计算可能仍在运行，结果会丢弃。停止或 30 分钟到期会清空本次观察。现有的其他定时任务由调度页单独管理。
- 标题变化、窗口最小化、关闭、捕获被阻止或模型不可用时会暂停。可恢复原窗口后继续，或停止并重新选择。独占全屏、受保护的窗口、极暗画面可能无法使用。建议先试无边框窗口模式。

## Windows

Choose **Watch window** in chat, or ask “Watch the game and give me tips.” Verify the title, executable and process ID before you select **Start watching**. Cancel if the window is ambiguous. Selection expires in two minutes. Windows may show the system capture border. This is an opt-in, read-only advisory panel. Its suggestions cannot run tools.

Only the selected window is sampled, even if covered. There is no desktop fallback. Avoid private content. Pause before switching tabs or documents, since the title can remain unchanged. Sampling runs every 12 or 5 seconds. The first frame and significant changes trigger advice when the worker is idle. Analysis starts at least 18 seconds or two intervals apart, whichever is longer. The timestamp identifies the frame. Check for reading errors and outdated suggestions.

Both models must run locally under Fold with vision support. API profiles and serial swapping are unavailable. No screenshots are saved by the observer. Pause prevents new sampling and discards late results. In-flight local computation may finish. Stop clears this session. Automatic expiry occurs after 30 minutes. Independent schedules are managed separately. Minimized, changed, dark, protected and exclusive fullscreen windows may pause observation. Restore the target, or stop and select it again.
