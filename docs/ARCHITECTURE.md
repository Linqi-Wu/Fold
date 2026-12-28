# Architecture / 代码导览

The Windows host sends requests to a Python controller. The planner proposes steps. The vision model can suggest positions when visual input is in scope. Local code validates the request, permissions and target before acting. A model answer alone cannot authorize a write.

Windows 宿主把请求交给 Python 控制器。规划模型提出步骤，已授权视觉输入时，视觉模型可提供候选位置。执行前由本机代码核对请求、权限和目标。模型的回答不能授予写入权限。

## Trace a text comparison / 跟踪一次文本核对

Use synthetic files `青箱.txt` and `蓝箱.md` with the line `批号：007-K`. Try `只读核对，禁止新建文件。请核对「青箱.txt」和「蓝箱.md」的「批号」是否一致？` This example follows the first-turn comparison route when enabled. Other requests may take different routes.

在两个临时文件中写入相同的批号，再发出上面的只读请求。以下是启用首次核对路径时的流程，其他任务可能走不同分支。

1. [center_core.py](../src/fold/center_core.py) dispatches the request. [permissions32.py](../src/fold/permissions32.py) checks read restrictions. 控制器分发请求，先检查是否允许读取。
2. [understand31.py](../src/fold/understand31.py) supplies the planner interface. `_bind` in `permissions32.py` checks the proposed filenames and field against the request. 模型接收请求文本，本机把候选文件名和字段与原话核对。
3. `_read` uses [project56.py](../src/fold/project56.py) for local evidence. A conflict returns a read-only result. Check source and line references. 本机核对原值，有冲突时只报告结果，检查文件名和行号。
4. `_permit` separately checks creation conditions. The example must leave both inputs unchanged with no pending write. A permitted new target can enter approval only after source and target checks. 新建条件另行判断。示例应保留原件且无待批写入。允许新建时仍需检查原件及目标，再进入审批。

Regression tests / 回归入口 · [permissions32](../tests/test_permissions32.py) · [understand31](../tests/test_understand31.py) · [project56](../tests/test_project56.py)

## Find a component / 按职责查找

Paths below are relative to `src/fold`. Keep historical import names stable while changing internals. Language changes affect labels, never action identifiers, approvals or model input.

下表相对 `src/fold`。调整内部结构时保留已有导入兼容性。切换语言只影响显示，不改动作标识、授权和模型输入。

| Area / 职责 | Entry points / 入口 |
| --- | --- |
| WebView2, tray and messages / 窗口、托盘和通信 | `CenterHost.cs` → `center.html`, `center.css`, `center.js` → `center.py`, `center_core.py` |
| Setup and language / 首次配置和语言 | `first_run32.py`, `language31.py`, `models27.js`, `model_config.py`, `discovery29.py`, `modelhub30.py` |
| Planner and vision / 规划与视觉 | `qwen.py`, `planning.py`, `model_api.py`, `holo.py`, `grounding.py`, `sight.py`, [window observation](WATCH45.md) |
| Approval and focus / 审批与焦点 | `approvals.py`, `background_mode.py`, `desktop_flow.py`, `action_engine.py`, `wincontrols.py` |
| History and memory / 历史和记忆 | `conversations47.py`, `memory48.py`, `layers93.py`, [sharing / 共享](SHARING94.md) |
| Agents and code / 智能体和代码 | `agents91.py`, [agent permissions / 智能体权限](PERMISSIONS92.md), `collab95.py`, `project96.py`, [projects / 项目](PROJECT99.md) |
| Skills and scheduling / 技能和调度 | `teaching20.py`, `sequence21.py`, `adapt22.py`, `scheduler.py`, `mission24.py`, `resume25.py`, `dialogue26.py` |
| Local plugins / 本机插件 | `mcp_hub.py`, `mcp_link.py`, `MCPPlugins` |
| Windows installation / Windows 安装 | `Deployment/package28.py`, `Deployment/doctor28.py`, `Deployment/FoldSetup.cs` |

## Source and private state / 源码与私有数据

`tests` holds offline fixtures. `scripts` contains test, inventory and build tools. The Windows installation separates application files in `App` from private state in `Data`. Always build from reviewed source. Never package a used installation.

`tests` 保存离线样例，`scripts` 负责测试、清单和构建。Windows 安装目录中 `App` 放应用，`Data` 放私有数据。仅使用审核过的源码构建，不要打包已使用的安装目录。

[Contributing / 参与开发](../CONTRIBUTING.md) · [Privacy / 隐私](../SECURITY.md) · [Build / 构建](BUILD.md)
