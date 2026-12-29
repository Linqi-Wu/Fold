# Architecture / 代码导览

The Windows host sends requests to a Python controller. The planner proposes steps. The vision model can suggest positions when visual input is in scope. Local code validates the request, permissions and target before acting. A model answer alone cannot authorize a write.

Windows 宿主把请求交给 Python 控制器。规划模型提出步骤，已授权视觉输入时，视觉模型可提供候选位置。执行前由本机代码核对请求、权限和目标。模型的回答不能授予写入权限。

## Trace a text comparison / 跟踪一次文本核对

Use synthetic files `青箱.txt` and `蓝箱.md` with the line `批号：007-K`. Try `只读核对，禁止新建文件。请核对「青箱.txt」和「蓝箱.md」的「批号」是否一致？` This example follows the first-turn comparison route when enabled. Other requests may take different routes.

在两个临时文件中写入相同的批号，再发出上面的只读请求。以下是启用首次核对路径时的流程，其他任务可能走不同分支。

1. [center_core.py](../src/fold/center_core.py) dispatches the request. [permissions32.py](../src/fold/permissions32.py) checks read restrictions. 控制器分发请求，先检查是否允许读取。
2. [understand31.py](../src/fold/understand31.py) supplies the planner interface. `_bind` in `permissions32.py` checks the proposed filenames and field against the request. 模型接收请求文本，本机把候选文件名和字段与原话核对。
3. `_snapshot` checks every source path before reading, then hashes the original bytes. [document_records.py](../src/fold/document_records.py) receives text through [project56.py](../src/fold/project56.py). It has no file or model access. [text_policy.py](../src/fold/text_policy.py) supplies common checks. 在绑定参数后再读取，不向模型提供文件正文。原值逐字比较，字段标签的相似性检查不能代替原样匹配。
4. [conditional_policy.py](../src/fold/conditional_policy.py) separates original protection, conflict instructions and whole-task restrictions. `_permit` checks the creation rule on the bound request. The read-only example ends with locations and no pending write. An authorized conditional copy also checks the literal against delivery rules before displaying the pending decision. 创建条件、原值与目标都要通过检查。任何模型答复均无法代替审批。
5. [workflow.py](../src/fold/workflow.py) binds `recordSchema` to new agreement plans and [scope41.py](../src/fold/scope41.py) validates it. Saved plans without a schema keep the earlier colon-only grammar. [reason41.py](../src/fold/reason41.py) replays the approved projection. 旧审批单保留原有语法，新审批单记录并验证解析版本。
6. For the new schema, [preflight44.py](../src/fold/preflight44.py) holds Windows handles on all originals during the final checks and exclusive write. [panels47.py](../src/fold/panels47.py) displays only the verified field. 仅在最终复核和写入期间锁定原件。写入前重查审批、原件摘要及物理行号，写后读回。来源面板只展示通过验证的字段，缺少证明时不展示整段原件。

**File names in local planning / 本地规划中的文件名**

When every text filename in the instruction has one clear spelling, the structured response permits those names, an empty selection and abstention. The field remains free text. Ambiguous spans keep the general schema. Neither path scans the directory to fix a spelling. The same role, order and access checks apply to both.

如果原话中的每个文本文件名都能唯一划定，规划模型可以选择这些完整名称、留空或放弃。字段仍可自由填写。边界不清时沿用通用结构，不扫描目录补全。两条路径都必须再核对名称、顺序、角色和访问范围。

**Where restrictions apply / 限制在哪里生效**

The archive and controller check the original instruction before reading selected attachments or named sources. A selected source counts even when its name is absent from the message. The write check runs separately on grounded source, field and target tokens. It cannot grant filesystem access. The reviewer sees the original wording. The temporary `decision37` field holds a reason code only and never grants approval.

对话层和控制器都先检查原话中的禁读要求。即使正文没有重复写出附件名，也要检查。核对之后，写入判断使用已经绑定的原件、字段和目标。它不能扩大读取范围。语义复核保留原始措辞，临时原因码不含原文，不能代替审批。

Regression tests / 回归入口 · [conditions](../tests/test_conditional_policy.py) · [scope and attachments](../tests/test_conditional_scope.py) · [field grammar](../tests/test_document_records.py) · [approval and readback](../tests/test_record_execution.py) · [paths and storage](../tests/test_paths36.py) · [permissions](../tests/test_permissions32.py) · [planner](../tests/test_understand31.py)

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
