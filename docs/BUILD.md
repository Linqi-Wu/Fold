# Build / 本地构建

## Requirements / 准备

Use Windows x64, CPython 3.12 x64 with tkinter and .NET Framework 4.8. Start with the virtual environment in [README](../README.md). The runtime lock records exact package versions from the reference build. Python packages must be available for the selected interpreter and platform. They are not bundled in the source ZIP. No model download is necessary for offline tests.

使用带 tkinter 的 64 位 CPython 3.12，按[中文首页](../README.zh-CN.md)配置环境。安装依赖时需要可用的软件源或本地 wheel 缓存。源码包不含模型和运行时。构建输出使用仓库外的空白新目录。安装器请用较短的本机路径。

## Source / 源码归档

~~~powershell
.\.venv\Scripts\python.exe -B scripts\build.py --out ..\Fold-local
~~~

The archive contains only paths in release-files.txt. It excludes Git metadata. Run scripts/dependencies.py to check the reviewed Python inventory. If changing a dependency, update the lock intentionally and review the diff produced by scripts/dependencies.py --write. Reproducibility checks apply to the source archive on the same toolchain. Compiled binaries can differ.

构建前检查 Git 文件清单、隐私规则、Python 依赖版本与许可文件摘要，随后运行测试。源码包使用固定条目顺序和时间戳。对比源码包 SHA-256 时请使用同一工具链。版本锁不等同于完整的安装包哈希锁。

## Optional local installer / 可选本地安装器

Add `--split` to the combined Windows build command to produce two single-file installers under `windows/x64` and `windows/ARM64`. Both include CPU and CUDA backends of the selected architecture. The interface and embedded Python still use x64 binaries, so the ARM64 edition needs Windows 11 with x64 application support.

为下方双架构构建命令加上 `--split` 即可分别生成 x64 和 ARM64 安装包。两个包都包含对应处理器的 CPU 和 CUDA 引擎。安装器在解压前检查系统类型。ARM64 版仍需 Windows 11 的 x64 应用兼容能力。

The single-file installer stores matching CPU and GPU library blocks once. The installer reconstructs them from previously verified files in a fresh staging directory and checks the original SHA-256 manifest. Keep all four engine directories in the build. No additional downloader or archive utility is required.

单文件安装包会合并不同架构引擎里重复的数据块。安装程序从临时目录中已经校验的文件还原组件，再逐个核对原始文件大小和 SHA-256。压缩只减少传输量，安装空间仍按完整清单预留。无需额外解压软件。

With Edge installed, run `python -B scripts/check_windows_ui.py` to check startup in both languages with an offline headless browser. This check uses simulated model offers. It does not open a desktop window, download weights or run inference.

已安装 Edge 时，可运行 `python -B scripts/check_windows_ui.py`。脚本用离线无头浏览器按宿主顺序载入页面，检查中英文首次启动和模拟推荐卡片。

Add `--cpu-only` to the Windows build command for a separate CPU package without CUDA libraries. Use a new output directory for each edition. See [hardware guidance](HARDWARE.md).

在 Windows 构建命令末尾添加 `--cpu-only` 可生成独立的 CPU 轻量包。请为两个版本选择不同的新目录。运行安装器时，`--verify` 只校验，`--recover` 在目标已占用时选择新的相邻目录。两项不可合用。

Supply an unpacked Windows x64 llama.cpp server distribution compatible with the flags in src/fold/server.py. See engine_files and cuda_files in src/fold/Deployment/package28.py. Use [Microsoft.Web.WebView2 1.0.2365.46](https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/1.0.2365.46/microsoft.web.webview2.1.0.2365.46.nupkg). The build checks the pinned SDK digest. Install WebView2 Evergreen on the target machine.

另行提供与服务参数兼容的 Windows x64 llama.cpp 发行目录和指定 WebView2 SDK。x64 目录需包含 ggml-cpu-x64.dll 和同版 CPU 后端。用 --arm-engine 指定含 ggml-cpu.dll 的 ARM64 发行目录即可制作双架构包。用 --cpu-engine 指定同版本的 x64 CPU 独立构建。CUDA 版本需要同架构的 CUDA 13 运行库。安装时按系统原生架构选择推理服务，ARM64 系统仍需要 Windows 的 x64 应用兼容能力。替换示例路径后运行下列命令。

~~~powershell
.\.venv\Scripts\python.exe -B scripts\build.py --out ..\Fold-full --engine D:\Tools\x64-cuda --cpu-engine D:\Tools\x64-cpu --arm-engine D:\Tools\arm64-cuda --sdk D:\Tools\webview2-1.0.2365.46.nupkg
..\Fold-full\windows\Fold-Setup-v1.0.0-alpha.27.exe --target D:\FoldCheck --local-link --secondary
~~~

The second command is a visible secondary-display installation test. It refuses to start without a secondary display and keeps the shortcut under the target directory. Close only the test instance when finished. Source CI runs no GUI tests, installers, model inference or external publication.

第二行仅用于已连接副屏的验收机，安装界面与主程序在副屏显示，快捷方式保留在测试目录。源码 CI 不启动桌面、推理或发布任务。安装包供本地验收，分发前请完成[第三方复核](../THIRD_PARTY_NOTICES.md)。
