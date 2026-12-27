# Architecture / 工程结构

| Layer | Files under src/fold | Responsibility |
| --- | --- | --- |
| Windows host | CenterHost.cs, center.html, center.css, center.js | WebView2 host, tray and message routing |
| Getting started | first_run32.py, models27.js, model_api.py | Environment checks, sample approval, local diagnostics and paired capability probes |
| Display language | language31.py, center.js, Deployment/FoldSetup.cs | Windows UI language, local override and bilingual labels |
| Controller | center.py, center_core.py | JSON lines bridge, worker and task state |
| Planner | qwen.py, planning.py, model_api.py | Planner requests, tools, local API adapters |
| Vision | holo.py, grounding.py, sight.py | Image grounding and target verification |
| Models | model_config.py, discovery29.py, modelhub30.py, models27.js | Role configuration, discovery, memory estimates and verified downloads |
| Execution | approvals.py, desktop_flow.py, action_engine.py, wincontrols.py | Approved operations and UI state checks |
| Learning | teaching20.py, sequence21.py, adapt22.py | Demonstrations, parameterized skills and versioned reuse |
| Scheduling | scheduler.py, mission24.py, resume25.py, dialogue26.py | Scheduling, handoff, checkpoints and clarification |
| Plugins | mcp_hub.py, mcp_link.py, MCPPlugins | Local stdio plugin discovery and tool permissions |
| Packaging | Deployment/package28.py, Deployment/doctor28.py, Deployment/FoldSetup.cs | Runtime assembly, offline self-test and local installation |

Historical module names support compatibility. A new model adapter should implement the role contract without changing control identity, execution approval or model ownership. The planner supplies candidate steps. The vision model proposes positions. The executor validates supported actions against the approved window. Screenshots and file creation require their own scope.

历史文件名用于兼容已有导入。规划、视觉和实际执行分别处理。规划模型提出步骤，视觉模型定位目标，执行层核对获准的窗口和操作。切换界面语言只影响显示，不重写任务、审批令牌、窗口标识或模型输入。

## Layout / 目录

- `src/fold` contains the application. Keep flat imports together.
- `tests` contains offline regression tests and synthetic fixtures.
- `scripts` contains source checks, inventory generation and local builds.
- `docs` contains developer guides and the Python distribution inventory.
- The installer separates read-only application files in App from private data in Data. Never use a populated installation directory as release input.
- 开发和发版使用源码树。个人数据、模型、实测截图和验收记录应在仓库外单独管理。
