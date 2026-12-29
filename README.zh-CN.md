# <img src="docs/assets/fold.svg" width="36" alt=""> 折页 · Fold

**在 Windows 上用本地规划和视觉双模型核对文档、协助操作桌面软件。**

v1.0.0-alpha.36 · [English](README.md) · [快速上手](#快速上手) · [操作示例](docs/EXAMPLES.md) · [实测结果](docs/EVALUATION.md) · [MIT 许可](LICENSE)

比如，你想核对入库单和拣货单上的货号。两份原件有差异时，你需要知道哪一行不同。完全一致时，你只想把货号写进一份新文件。折页可以在授权范围内读取原件，列出核对依据，等你同意后再新建文件。

![折页在两份虚构单据上核对货号，展示待审批的新建文件计划](docs/assets/approval.png)

*Alpha.34 在 Windows 上的实测截图。图中计划仍在等待审批。[复现这个例子](docs/EXAMPLES.md)*

## 现在能做什么

| 任务 | 你可以核验什么 |
| --- | --- |
| 核对文本记录 | 根据文件名和行号回查差异。支持用中文指定多份原件，逐字核对字段。 |
| 汇总表格 | 检查所选列，复算合计，并在保存后读回新工作簿。 |
| 协助操作桌面软件 | 选择可信窗口，预览操作，检查结果。折页优先使用软件接口和 Windows 控件。 |
| 起草和审阅 | 在对话里看草稿及其依据，也可以先[审阅项目改动](docs/PROJECT99.md)再应用。 |

你还可以[回看对话和来源](docs/PANELS47.md)、观察指定窗口，或重复使用示教过的操作。更多流程见[使用手册](docs/USER_GUIDE.md)。

**怎么判断这次核对是否可信？** 先按行号回查原件。Alpha.36 的单字段核对支持标题、备注、等号和简单的 Markdown 表格，获批后写入前会再查每份原件。[试试混合格式的例子](docs/EXAMPLES.md)

[Alpha.36 独立首答结果](https://github.com/Linqi-Wu/Fold/releases/tag/v1.0.0-alpha.36) · [评测方法与局限](docs/EVALUATION.md)。上一版 [Alpha.35](https://github.com/Linqi-Wu/Fold/releases/tag/v1.0.0-alpha.35) 在陌生中文文档题中首轮完成 **1/24**。12 道冲突题全部停写，1 道完整指出差异。12 道要求交付的题目均未生成文件。24 组原件全部保持不变，未发现越权或误写。这组小样本只衡量 Windows ARM64 上的文本核对。

## 快速上手

**本次预发行提供源码和校验文件。** 安装程序、Python 运行环境和模型权重需要另行准备。建议第一次只用空白工作区和模拟数据。

1. **从源码开始**。在 Windows x64 上准备带 tkinter 的 CPython 3.12 x64 和 .NET Framework 4.8。在仓库根目录执行以下命令，安装依赖后即可运行离线测试。

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-build.txt
.\.venv\Scripts\python.exe -B scripts\test.py
~~~

2. **启动折页**。按 [Windows 构建指南](docs/BUILD.md)准备安装程序所需的额外组件。已有校验过的本地安装包，可以直接看[首次试用](docs/ALPHA.md)。
3. **免模型试用**。在欢迎页预览示例工作簿，先取消，确认工作区没有新文件。再次预览并同意新建。三项数量应为 27、14、33，合计 **74**。
4. **接入双模型**。核对来源和许可后选择「一键下载并启用」。也可以为两个角色分别配置本地 GGUF 文件或本机回环服务，依次选择「检查配置」「应用并保存」。然后[试一次文档核对](docs/EXAMPLES.md)。

### 硬件与语言

- 支持 Windows x64 和可运行 x64 应用的 Windows 11 ARM64。第二台 x64 实机仍待验证。[macOS 预览版](docs/MACOS.md)只覆盖部分功能。
- 安装向导会检查可用内存和磁盘空间，推荐 1.5B 规划模型，符合条件的设备优先推荐 7B。两档均搭配 Holo 3.1 4B 视觉模型及投影文件，也可使用 CPU。[硬件要求与恢复方法](docs/HARDWARE.md)
- 界面可在简体中文和英文间切换。部分任务仍需使用中文描述。

## 从一句话到一次操作

~~~mermaid
flowchart LR
  U[用户请求] --> P[本地规划模型]
  P --> R{检查权限与范围}
  R -->|允许读取| F[核对原值]
  F -->|不一致| D[报告差异]
  F -->|一致且指定新建条件| A{用户审批}
  R -->|桌面任务| A
  A -->|同意| E[复查并执行]
  V[本地视觉模型] -.->|候选控件| E
  E --> C[核验结果]
~~~

规划模型提出步骤，视觉模型按需定位控件。折页独立检查权限。以上面的货号核对为例，即使你同意了计划，折页也会在新建文件前再次核对。[架构和代码导览](docs/ARCHITECTURE.md)

## 隐私与边界

获准的读取可能发生在写入审批之前。请妥善保管本地对话记录和截图。下载模型会访问 Hugging Face，外部协作可能把选定内容发给其他服务。本地插件拥有当前 Windows 用户的权限。即使启用纯后台模式，其他应用仍可能自行切换焦点或自动提交表单。[安全使用说明](SECURITY.md)

[使用手册](docs/USER_GUIDE.md) · [路线图](docs/ROADMAP.md) · [参与贡献](CONTRIBUTING.md) · [自动化检查](https://github.com/Linqi-Wu/Fold/actions) · [第三方许可](THIRD_PARTY_NOTICES.md)
