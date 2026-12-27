# Fold · Third-party notices / 第三方组件说明

The MIT notice in LICENSE applies to original Fold contributions. Other components retain their own terms. The source archive excludes downloaded runtimes, compiled tools, model weights, example user data and Python distributions.

## Included source

The two text-cleaning functions and supporting expressions in `src/fold/uia_text.py` are adapted from [Windows-MCP at b4733e65](https://github.com/CursorTouch/Windows-MCP/blob/b4733e65edf49b401cb3dd507e6a8ef1daa4284d/src/windows_mcp/desktop/utils.py). Copyright (c) 2025 JEOMON GEORGE. The original MIT notice is preserved in [Windows-MCP-LICENSE.md](src/fold/Windows-MCP-LICENSE.md) and in the application directory. UFO, UI-TARS Desktop and OpenAdapt were evaluated as design references. Their runtimes are not bundled.

## Build inputs and local installer

The [dependency inventory](docs/DEPENDENCIES.json) records declared license metadata and SHA-256 hashes of identified license and notice files for the locked Python environment. It covers 41 runtime distributions and packaging as a build tool. It is not an exhaustive bill of materials for embedded native components. The local installer includes a copy named DEPENDENCIES.json.

| Component | Local packaging and release review |
| --- | --- |
| CPython, Tcl/Tk, OpenSSL, VC runtime | The runtime includes Python's LICENSE.txt. Review individual bundled library notices and Microsoft runtime rights against the chosen distribution. See [Python licensing](https://docs.python.org/3/license.html). |
| WebView2 | The pinned SDK package includes a license copied to WebView2/LICENSE.txt. The installed Evergreen runtime is a system prerequisite. See [Microsoft's redistribution guidance](https://learn.microsoft.com/microsoft-edge/webview2/concepts/distribution). |
| llama.cpp, GGML, OpenMP | See the [upstream license](https://github.com/ggml-org/llama.cpp/blob/master/LICENSE). The local engine supplies LICENSE-LLVM-OpenMP. Match the engine revision and all applicable notices before public binary distribution. |
| CUDA runtime, cuBLAS | Optional GPU builds include NVIDIA DLLs. Verify the exact redistributable files and version-specific conditions under the [CUDA agreement](https://docs.nvidia.com/cuda/eula/index.html). |
| fpdf2, certifi | The inspected distributions declare LGPL-3.0-only and MPL-2.0 respectively. Review [LGPL 3](https://www.gnu.org/licenses/lgpl-3.0.en.html) and [MPL 2.0](https://www.mozilla.org/en-US/MPL/2.0/) and prepare applicable notices and corresponding source access before sharing a binary. |
| Playwright, Node, Python wheels | Review bundled third-party notices including browser driver and nested DLL dependencies. Browser applications are provided separately by the user. |
| Models and external plugins | Each publisher supplies its own terms. No model license is granted by the Fold license. |

## 发布范围

仓库中的自有代码采用 MIT。复用的 Windows-MCP 代码保留原作者许可。依赖清单记录开发环境中实际发现的许可证文件和摘要。模型、第三方安装包和运行时没有放入源码归档。Windows 本地安装包仅用于验收，公开分发前仍需按上表核对各二进制来源、版本、声明和相应的源码提供方式。

## Mac compatibility preview

The optional Mac build embeds [CPython](https://github.com/astral-sh/python-build-standalone) 3.12.16 with its LICENSE.txt, [PyObjC](https://github.com/ronaldoussoren/pyobjc) 10.3.2, [certifi](https://github.com/certifi/python-certifi) 2026.11.20 and the CPU server built from [llama.cpp](https://github.com/ggml-org/llama.cpp/tree/07fd344e190e8ff149f62648f70cabeefe08a1c7) under MIT. The preview retains the wheel metadata and source license notices. See macos/artifacts.lock for pinned inputs. The HFS image writer and compiler are build tools only. No model weights ship with the app. Verify the bundled runtime and transitive license notices before public distribution.
