# Fold v1.0.0-alpha.12 · 首次试用 / First run

[选择安装版本与恢复方法 / Editions and recovery](HARDWARE.md)

首次打开通用版时，可以在欢迎页选择「一键下载并启用」。两个角色和投影文件一起下载，支持暂停和恢复。下文分别选择模型的操作适用于手动配置。

On first launch, **Download & enable both** fetches the recommended planner, vision model and projector together. You can pause and resume. The individual model steps below describe manual setup.

## 中文

这是 Windows 本地公测候选。按系统类型选择 x64 或 ARM64 版。Windows 11 ARM64 须支持运行 x64 应用。请先用模拟数据。源码包需要按[构建说明](BUILD.md)生成安装程序。独立版使用者先核对安装包来源和 SHA-256，在可写的新目录安装。请保留旧版本和工作区，避免覆盖。系统警告或校验异常时请停止。

1. **检查环境**。首次打开会检测本地组件、工作区、磁盘、内存和候选模型。左下角可以切换语言。缺少 WebView2 时请从 [Microsoft](https://developer.microsoft.com/microsoft-edge/webview2/) 获取运行时。工作区异常时请改用普通本地目录，避开目录链接。
2. **免模型试用**。先在欢迎页选择「核对两段原文」，用[两条示例记录](COMPARE81.md)核对，确认 4 个字段有 3 项差异。关闭表单后进入「免模型试用」。选「预览汇总」，先取消一次，确认没有新文件。重新预览，确认新建 Excel 后检查工作区。六笔入库记录按品名汇总应为 27、14、33，合计 **74**。预览五分钟内单次有效。重名或超时后需要重新预览。
3. **连接模型**。已有权重时检查角色和投影。若权重正在使用，请在「手动配置」中填写已获授权的本机服务地址和模型 ID。内存不足时先试用示例或接入已有服务。没有权重时可按下方建议逐项查看清单、核对许可、确认下载，完成后重新检测。检查配置，通过后应用并保存。
4. **验证能力**。在「示例任务」分别检查规划端工具调用和视觉端定位。使用无操作工具和合成图片。若未通过，检查工具模板、图片输入、对应投影和 0–1000 坐标格式。示例表格成功仅说明文件流程正常。已配置用户可在「模型与资源」重新打开「入门指南」。
5. **记录反馈**。记录从启动到首个文件的耗时、卡在哪一步、期望和实际现象。可从「检查环境」预览诊断摘要，确认后仅在工作区新建文本。请自行检查内容，再决定是否手动分享。不要提交路径、密钥、对话、原始日志或用户文档。敏感问题请参阅[安全说明](../SECURITY.md)。

## English

This Windows alpha uses disposable inputs. Choose x64 or ARM64 according to the processor. Windows 11 ARM64 needs x64 app support. If starting from source, [build the installer](BUILD.md). Verify the origin and SHA-256 of the installer and choose a new writable location. Preserve previous installations and workspaces. Stop on integrity warnings.

1. **Check system** reviews runtime files, temporary workspace access, available disk space, memory and local model candidates. Switch languages at the bottom left. If needed install [WebView2](https://developer.microsoft.com/microsoft-edge/webview2/). Choose a regular local folder without links.
2. **Try without models**. First, choose **Compare two texts** on the welcome screen. Check the [sample pair](COMPARE81.md) for three differences in four fields. Close the form and choose **Try without models**. Preview and cancel once. Check that no file was created. Preview again and approve a new workbook. Look in Workspace for three quantities of 27, 14 and 33, totaling **74**. Previews expire after five minutes and can be used once. Preview again after a name collision.
3. **Connect models**. Review local suggestions and the vision projector. If weights are in use or memory is low, use authorized loopback services in Manual setup or try the offline sample. For new downloads, review each repository, license and manifest separately, confirm and rescan. Check settings before applying.
4. **Try a task**. Test the planner's tool call and visual grounding with a dummy tool and a synthetic image. If a check fails, review the chat template, image input, projector and 0–1000 coordinate format. The spreadsheet sample tests file handling only. Return via the guide in the models page.
5. **Give feedback**. Note time to the first file, where you got stuck, expected and actual results. Preview diagnostics in Check system. Saving creates a local text file. Review it before sharing manually. Omit paths, keys, chats, raw logs and personal files. See [security guidance](../SECURITY.md) for sensitive issues.

## 可选模型 / Optional models

- 规划 / Planner · [Qwen2.5 7B](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF) or [Qwen2.5 1.5B](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) · Q4_K_M
- 视觉 / Vision · [Holo 3.1 4B community GGUF](https://huggingface.co/mradermacher/Holo-3.1-4B-GGUF) · Q5_K_M + matching F16 mmproj

资源建议仅用于初筛，能力取决于实际权重和运行环境。查询和下载会访问 Hugging Face。折页不附带模型。

Estimates only screen for resources. Validate both roles on your hardware. Repository queries and downloads contact Hugging Face. No weights are bundled.
