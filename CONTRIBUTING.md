# Contributing / 参与开发

Start with a small change and a reproducible example. For sensitive reports, use [SECURITY.md](SECURITY.md). See the [code map](docs/ARCHITECTURE.md) and [roadmap](docs/ROADMAP.md) before proposing a larger change.

先用虚构数据复现一个问题，每次提交只解决一件事。敏感问题请按[安全说明](SECURITY.md)私下反馈。较大改动先看[代码导览](docs/ARCHITECTURE.md)和[计划](docs/ROADMAP.md)。

## Windows offline tests / Windows 离线测试

From the repository root in PowerShell, use CPython 3.12 x64 with tkinter and .NET Framework 4.8. Dependency installation needs a package source or wheel cache. Tests need no weights, credentials or running services.

在仓库根目录打开 PowerShell。准备带 tkinter 的 x64 版 Python 3.12 和 .NET Framework 4.8。安装依赖需软件源或本地缓存，之后测试无需下载模型、登录或启动服务。

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-build.txt
.\.venv\Scripts\python.exe -X utf8 -B scripts\test.py
~~~

On Linux, try the portable subset with Python 3.12 and the standard library. These checks cover calculations, receipts and source identity only.

Linux 下可用 Python 3.12 标准库检查计算、评测回执和源码标识。这部分结果不能代表 Windows 整机或双模型实测。

~~~sh
python -I -S -B -X utf8 scripts/cloud53.py
python -I -S -B -X utf8 tests/test_grid54.py
python -I -S -B -X utf8 scripts/core54.py --app src/fold
~~~

## First contributions / 适合首次贡献的任务

| Area / 方向 | A useful small change / 可以交付的改动 |
| --- | --- |
| Permissions / 权限 | Extend `tests/test_permissions32.py` with a synthetic read-only request. Assert no write is queued and both inputs remain unchanged. 用只读核对请求验证不排队写入，原件不变。 |
| UI / 界面 | Reproduce a clipped bilingual label in a narrow panel. Preserve unsent text and stable action IDs. 修复窄屏中英文截断，保留草稿和动作标识。 |
| Documentation / 文档 | Try the [build guide](docs/BUILD.md) from a fresh checkout. Document one missing prerequisite with the exact failing step. 用干净副本验证构建步骤，说明缺失的前置条件及失败位置。 |

## Before opening a PR / 提交前

1. Add a focused regression with temporary synthetic files and local mocks. Test refusals as well as success. Keep independent tasks and answer keys out of development. 用临时文件复现，验证通过和拒绝两条路径。不使用未公开评测题或答案开发。
2. For UI work, run `.\.venv\Scripts\python.exe -B scripts\check_windows_ui.py` with Edge installed. This uses simulated input in a headless browser. Verify any visible native test on a secondary display without taking focus. Skip and disclose missing hardware. 界面测试注明模拟或真机。可见窗口仅在已确认的副屏上运行，不抢焦点，无副屏则注明未测。
3. Review the diff and sorted `release-files.txt`. Update the list for added, moved or removed files. Preserve licenses and provenance in [third-party notices](THIRD_PARTY_NOTICES.md). 手工检查差异与清单，保留第三方来源和许可。禁止提交本机数据、模型、安装包和密钥。
4. Build the source archive in a **new** directory outside the repository. Include sanitized results and anything untested. Release publication is a separate maintainer action. 在仓库外新目录验证源码归档，附脱敏结果和未测范围。发布由维护者另行安排。

~~~powershell
.\.venv\Scripts\python.exe -X utf8 -B scripts\build.py --out ..\Fold-local
~~~
