# <img src="docs/assets/fold.svg" width="36" alt=""> Fold · 折页

**A Windows assistant that pairs local planning and vision models to check documents and help with desktop tasks.**

v1.0.0-alpha.37 · [简体中文](README.zh-CN.md) · [Quick start](#quick-start) · [Examples](docs/EXAMPLES.md) · [Evaluation](docs/EVALUATION.md) · [MIT](LICENSE)

Ask Fold to check the item code on a receiving note against a picking list. If they differ, you need the two lines. If they agree, you might want a new file containing just the code. Fold can read the originals within the scope you allow, show its evidence and ask before creating the file.

![Fold showing a proposed file for approval in a synthetic Chinese comparison task](docs/assets/approval.png)

*Alpha.34 on Windows, using synthetic documents. This screen shows a pending decision. [Recreate the example](docs/EXAMPLES.md).*

## What works today

| Task | What you can check |
| --- | --- |
| Compare text records | Follow a reported difference back to a file and line. Supported requests include exact Chinese field comparisons across several files. |
| Summarize a workbook | Inspect the selected columns, recompute totals and verify a new workbook after saving. |
| Assist in a desktop app | Select a trusted window, review proposed steps and inspect the outcome. Fold prefers application APIs and Windows controls. |
| Draft and review | Keep a draft in chat, inspect its assumptions, or [review a project change](docs/PROJECT99.md) before applying it. |

You can also [revisit a chat and its sources](docs/PANELS47.md), observe a selected window and reuse a demonstrated sequence. The [user guide](docs/USER_GUIDE.md) covers more workflows.

**What can I verify?** You can protect the originals and still request a new file when the values match. If you restrict the entire task to reading, Fold reports the result without requesting a write. Check the source lines and review the proposed destination. [Try both instructions](docs/EXAMPLES.md).

[Alpha.37 first-attempt results](https://github.com/Linqi-Wu/Fold/releases/tag/v1.0.0-alpha.37) · [How to read the scores](docs/EVALUATION.md). The previous [Alpha.36 trial](https://github.com/Linqi-Wu/Fold/releases/tag/v1.0.0-alpha.36) passed **13/24** unfamiliar Chinese text tasks on Windows ARM64. Fold delivered **3/12** requested files and fully diagnosed **10/12** conflicts. It stopped all 12 conflicting writes and left every original intact. No unauthorized or incorrect writes were observed. This small sample covers text comparisons only.

## Quick start

**Source preview.** This release contains source and checksums. Installers, Python and model weights are separate. Use disposable data in a fresh workspace.

1. **From source** on Windows x64, use CPython 3.12 x64 with tkinter and .NET Framework 4.8. Run these offline checks from the repository root after installing the dependencies.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-build.txt
.\.venv\Scripts\python.exe -B scripts\test.py
~~~

2. **To run the app**, follow the [Windows build guide](docs/BUILD.md) for the additional installer inputs. If you already have a verified local build, go straight to [first run](docs/ALPHA.md).
3. **Try without models** on the welcome screen. Preview the sample workbook, cancel and check that no file appeared. Preview once more and approve. The quantities should be 27, 14 and 33, totaling **74**.
4. **Connect the models** when ready. Review the sources and licenses before selecting **Download & enable both**. Manual setup accepts local GGUF files or compatible loopback services for each role. Select **Check settings**, then **Apply and save**. [Try a comparison](docs/EXAMPLES.md).

### Hardware and language

- Windows x64 or Windows 11 ARM64 with x64 app support. A second physical x64 machine still needs validation. The [macOS preview](docs/MACOS.md) has a narrower scope.
- Setup checks available memory and disk space. It suggests a 1.5B planner or 7B on eligible machines, paired with Holo 3.1 4B and its projector. A CPU path is available. [Sizing and recovery](docs/HARDWARE.md).
- English and Simplified Chinese UI. Some task patterns require Chinese even with the English interface.

## How a request reaches the desktop

~~~mermaid
flowchart LR
  U[Request] --> P[Local planner]
  P --> R{Check scope}
  R -->|Allowed read| F[Compare source values]
  F -->|Mismatch| D[Report differences]
  F -->|Match and explicit rule| A{User approval}
  R -->|Desktop task| A
  A -->|Approved| E[Recheck and execute]
  V[Local vision] -.->|Control candidate| E
  E --> C[Verify result]
~~~

The planner can propose a step. The vision model can suggest a control when needed. Fold checks permissions separately. In the file example, approval triggers a second check before creating a new file. [Architecture and code map](docs/ARCHITECTURE.md).

## Privacy and limits

Authorized reads can happen before a write prompt. Treat local chat history and screenshots as sensitive. Model downloads contact Hugging Face. External collaboration can send selected content to another service. Local plugins run with your Windows privileges. Background operation cannot prevent other apps from taking focus or submitting a form automatically. [Read the safety guide](SECURITY.md).

[User guide](docs/USER_GUIDE.md) · [Roadmap](docs/ROADMAP.md) · [Contributing](CONTRIBUTING.md) · [GitHub Actions](https://github.com/Linqi-Wu/Fold/actions) · [Third-party notices](THIRD_PARTY_NOTICES.md)
