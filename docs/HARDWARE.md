# Fold v1.0.0-alpha.10

本次 GitHub 预发行仅提供源码与校验文件。以下安装程序名称对应[本地构建](BUILD.md)的产物。

This prerelease provides source and checksums only. The installer names below refer to [local builds](BUILD.md).

## 分架构版本首次安装

按 Windows 系统类型选择 Fold-Setup-v1.0.0-alpha.10-x64.exe 或 Fold-Setup-v1.0.0-alpha.10-ARM64.exe。ARM64 版需要 Windows 11 的 x64 应用兼容支持。引擎无法枚举 CUDA 设备时自动使用随附的独立 CPU 引擎。首次检测无需联网。双模型常驻时，可用内存和提交额度扣除系统余量后，须满足两端权重和投影文件总量的 1.12 倍加 4 GiB，磁盘须额外预留 1 GiB。符合条件的统一内存 GPU 或空闲显存至少 6 GiB 的 CUDA 设备，若总内存至少 24 GiB，优先尝试 7B。其他情况优先使用 1.5B。已下载和未完成的同版本规划模型优先复用。两档均使用 Holo 3.1 4B 和 F16 投影。

核对下载量和模型许可后，选择「一键下载并启用」。下载会访问 Hugging Face。文件按固定版本和 SHA-256 逐一验证。实际加载前重新检查内存、上下文和显存。加载后用无操作工具和合成图片检查，全部通过才保存。暂停或中断后可重新检测并继续。出现损坏提示时请到模型中心检查。已有配置不会自动替换。

Use **Fold-Setup-v1.0.0-alpha.10-x64.exe** on Windows x64 or **Fold-Setup-v1.0.0-alpha.10-ARM64.exe** on Windows 11 ARM64 with x64 app support. The bundled CPU runtime is selected when CUDA cannot be enumerated. On first launch choose **Download & enable both**. The standard pair uses a 7B planner on eligible CUDA PCs with 24 GiB or more RAM and unified memory or at least 6 GiB of free VRAM. Otherwise Fold prefers 1.5B. Both use Holo 3.1 4B plus its projector. Check the listed sources and terms first. Downloads resume after rescan. Storage, memory, hashes, actual tool calling and image grounding are checked before saving.

## 按需轮换 / On demand

常驻组合超出当前内存或磁盘预算时，折页会评估 CPU 轮换。首装约需下载 2.49 GiB，另留 1 GiB 空间。至少需要系统可见内存 8 GiB、可用物理内存 4.5 GiB，以及可读取时至少 4.5 GiB 的剩余提交额度。每次推理前会再次检查。启动时会重新验证权重并测试两端。单次请求结束就释放模型进程。两端上下文各为 2,048，适合短指令。反复加载增加等待时间。长材料、多工具任务和需要规划端图片复核的操作可能无法完成。验证未通过时请检查实际可用内存和引擎。

When the resident pair exceeds memory or disk limits, Fold can offer the CPU-only 1.5B planner and Qwen3-VL 2B with a Q8 projector. Allow 2.49 GiB of downloads plus 1 GiB spare, at least 8 GiB visible RAM and 4.5 GiB each of free physical memory and available commit when reported. Each request loads one role and releases its process. Both have a 2,048-token context. Expect slower switching. Use short tasks. Long workflows and planner image review may be unavailable.

Sources / 下载来源 · [Qwen3-VL 2B](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct-GGUF) · [Qwen 1.5B](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) · [Qwen 7B](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF) · [Holo GGUF](https://huggingface.co/mradermacher/Holo-3.1-4B-GGUF)

## 手动配置与可选构建

分架构安装包均使用 .NET Framework 4.8 和 Edge WebView2 Evergreen。都含独立 Python 运行环境、表格示例、双角色模型设置和本机 API 支持。请核对来源和文件摘要后再运行。安装包不含模型。

| 电脑情况 | 建议 |
| --- | --- |
| 无独显、Intel / AMD 显卡、只使用本机 API | 两个分架构包均可在 CPU 上运行。开发者也可选择构建只含 CPU 库的轻量包。 |
| 希望使用 NVIDIA 加速 | 请按系统类型选 x64 或 ARM64 版，两个包都带有 CUDA 运行库。检测引擎实际枚举的设备和可用显存。驱动或读数异常时优先尝试 CPU 兼容参数。 |
| 8 GiB 或当前可用空间很少 | 优先检查是否支持按需轮换。否则先「免模型试用」，或连接两个已获授权的本机接口。运行服务仍会占用本机资源。 |
| 16 GiB 左右 | 先看「节省内存」的估算，考虑小型量化模型或一个本机服务加一个本地文件。 |
| 32 GiB 及以上 | 从「自动」开始。大模型、视觉投影和长上下文仍可能超过预算。 |

**开始使用**　打开「模型与资源」→「入门指南」→「连接模型」，选两个候选。预览不同硬件方案，点击「填入建议」，核对文件和上下文，再「检查配置」并「应用并保存」。保存的是具体参数。换机器后请重新检测。检查本机文件不会加载权重，实际加载时会再核对资源。用「示例任务」验证工具调用和图片定位。

- 自动根据模型上限和预算缩短上下文。节省内存方案把规划和视觉上下文分别限制在 8,192 和 4,096 以内。CPU 兼容方案两端最多 4,096，关闭 GPU 层、缓存和投影卸载，速度可能较慢。三种方式都保留接口配置。
- 保守估算为权重、分片、投影和上下文缓存之和乘 1.08，每个本机文件角色另留 1.25 GiB。系统内存与 Windows 提交余量分别预留，取较小预算。独显按第一块可识别设备的可用显存乘 0.85 后减 0.75 GiB，优先给视觉端分配。识别到 N1X 时只计算共享内存一次。不会叠加多卡容量。
- 估算存在误差，含特殊结构、共享内存、驱动和缓存设置的机器可能差异较大。切换前检查会考虑旧模型仍占用资源，真正加载时重查。CPU 模式同样需要足够内存。显存告警时先降低层数或在表单点击「CPU 兼容参数」。内存告警时请释放资源、选择更小权重或接入已有服务。不会自动改动系统设置、终止其他程序或下载权重。

## 安装失败怎么办？

检查可用磁盘、目录权限和 WebView2 后点「重试」。目录冲突或旧安装校验失败时，点「改装到新目录」。新副本保存在带编号的相邻目录，保留原目录，不自动迁移模型配置、工作区或记录。请通过新目录的 App\Fold.exe 打开，确认无误后再自行处理旧版。缺少模型分片时请补齐同目录文件并选择第一片。安装器校验失败请核实来源和摘要。

## Choose an edition

Both architecture-specific installers require .NET Framework 4.8 and Edge WebView2 Evergreen. They include Python, a spreadsheet sample and two model roles. Verify the source and checksum. No weights are included.

- The optional developer build **Fold-Setup-v1.0.0-alpha.10-CPU.exe** suits local API users and PCs without a supported NVIDIA GPU. It omits CUDA libraries. Intel and AMD GPUs do not receive native acceleration in this package. CPU compatibility still depends on the bundled engine.
- Both **x64** and **ARM64** split packages include CUDA libraries. If the device or memory reading is unavailable, try CPU mode.
- Start with the offline sample or existing loopback services on 8 GiB PCs. Around 16 GiB, consider a small quantized pair or mixed setup using Low memory. Start with Auto on larger PCs. These are suggestions. Available resources determine actual fit.

Under Models & resources, select two candidates, review a profile, then use the suggestion, check settings and apply. Auto scales context to available memory. Low memory caps planner and vision at 8,192 and 4,096 tokens. CPU only caps both at 4,096 and disables GPU layers, KV and projector offload. API fields are preserved. Saved settings contain the resulting parameters. Rescan on another computer and test both roles.

Estimates include shards, projectors, KV cache and a runtime margin. Both physical memory and available Windows commit constrain the budget. The first GPU's available memory is shared across roles with a reserve. N1X shared memory is counted once. Multi-GPU capacities are not combined. A live check can assume current models will be released. Startup checks free resources again. If memory is tight, lower GPU layers or use the CPU preset for VRAM errors, and choose smaller weights or existing services for system memory errors.

## Recovery

Check free space, folder access and WebView2 before selecting **Retry**. For a conflicting directory or failed installation check, choose **Install in new folder**. Fold uses a numbered sibling folder and preserves the original. No settings or user data are migrated. Open App\Fold.exe in the new location. For split GGUFs, place all parts together and select the first one. Stop on installer integrity warnings and verify the source and hash.
