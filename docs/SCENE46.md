# 折页 46 · 窗口观察与决策提示

## 在 Windows 上使用

1. 打开折页，等待本机双模型就绪。选择「窗口观察」，或在「智能选择」中输入「持续观察我的文明 6，只在需要做选择时提出建议」。
2. 检查窗口标题、进程和本次关注点。点击「开始观察」才会读取。默认间隔 12 秒，可以选 5 秒。模型只在空闲时分析。生成期间若缺少近期画面，折页会补取一帧核对关键区域。
3. 查看提示上方的依据与取画时间。「模型与文字识别一致」表示模型读出的文字与 Windows 本机文字识别相符，建议本身仍需判断。「文字识别 · 参考提示」使用识别到的界面文字和预设规则。关键区域改变、文字无法核对或建议生成超过 32 秒时会暂缓。过时内容只在历史里显示。
4. 「近期画面」仅记录本次观察通过检查的标签。最多保留 8 次状态，取近 150 秒的最后 5 次给模型作参考。持续看到同一项时会累计次数。相同决策短时间内不重复提醒。暂停后清理场景记忆，先前提示移入历史。停止、关闭折页或到达 30 分钟后清除观察状态。

仅支持折页托管、能读取图像的两路本机模型，无工具调用或游戏输入。需要 Windows 本机文字识别语言包及系统自带的 .NET Framework 编译环境。首次使用会在状态目录编译本机文字读取组件，仅通过内存传递图像。无法使用时会提示并暂缓。系统捕获边框可能短暂出现。标题改变、最小化或捕获受限可能暂停观察。

本机识别可能误读小字号、图标、滚动列表和数字。游戏内聊天区域按测试布局遮挡部分画面，窗口缩放、模组和不同布局均可能使遮挡失效。请避免观察敏感窗口。切换同一窗口中的页面前请先暂停。选择屏幕依据不能保证策略最优。

## Windows guide

Choose **Watch window** after both local vision-capable models are ready. Verify the window, set a goal and select **Start watching**. No input is sent to the target. The observer samples every 12 or 5 seconds and can request a fresh frame before publishing. An operating system capture outline may appear.

A **Visual and text match** confirms agreement on a visible label only. **Text-based tip** identifies a preset suggestion based on recognized interface text. Advice can be wrong. Missing evidence, changes to the relevant area or delays over 32 seconds can suppress an update. The current session retains up to eight recent label transitions, using up to five from the past 150 seconds as context. Pausing clears this context. Stop or automatic expiry after 30 minutes clears the session.

Local Windows OCR language support and the .NET Framework compiler are needed. The reader is built on first use. Images pass through memory only. Small text, icons, scrolling content and overlays are difficult to verify. The optional game-region mask cannot cover every layout. Avoid private windows and pause before switching documents. See [window controls](WATCH45.md) for the original controls and setup.
