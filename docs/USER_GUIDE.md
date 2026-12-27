# Fold on Windows

Read HARDWARE.md in the application folder for both editions, memory profiles and installation recovery.

[中文使用说明](../src/fold/Deployment/独立版使用说明.md) · [Build from source](BUILD.md)

## First task · 0.1.0 Alpha

Check system tests temporary workspace access, engine files, memory, disk and model discovery. Preview diagnostics shows the exact fields available for optional local export. Nothing is submitted automatically.

Choose **Try without models** for a six-row inventory exercise. Review the numbers and confirm once to create an Excel workbook in Workspace. The expected total is 74. Fold reopens the file and checks its cells. This checks local file handling only and requires neither Office nor model weights.

Under **Connect models**, use a discovered pair or review both model downloads separately. Include the matching projector. Rescan, check settings and apply. Choose **Run model checks** under **Try a task** after both roles are ready. Synthetic tool and image requests do not execute tools or capture your screen. Return via **Models & resources → Get started**.

## First launch

Use a Windows x64 machine with .NET Framework 4.8 and WebView2 Evergreen. Run the local installer or build your own copy. The first-run screen will scan local model folders and known loopback APIs. Choose **Model hub** to look for a public GGUF or **Manual setup** to use an existing service.

The language selector at the bottom left defaults to **Language · System**. Fold reads the Windows display language. Chinese locales select Simplified Chinese, other locales select English. Choose English or 简体中文 to override it. Re-select the system option to restore detection. Changes apply to the interface and are stored in Data/LocalData/language.json. Restart Fold after a Windows language change. Input text, files, model responses and task history keep their original language. Some rule-based commands, template tokens, generated reports, diagnostics and plugin descriptions still use Chinese.

## Connect a pair

1. The planner interprets tasks and calls tools. Assign a compatible local GGUF or a local chat endpoint with tool support.
2. The vision model locates controls. Provide a matching vision projector or a local endpoint accepting images and returning coordinates on a 0–1000 scale.
3. For a local API enter a loopback base address such as `http://127.0.0.1:8080/v1` and the exact model ID. For authenticated services set FOLD_PLANNER_API_KEY or FOLD_VISION_API_KEY in the launching environment. Never paste keys into a task.
4. Choose **Check settings** and review both roles before **Apply and save**. Applying reconnects services and clears current chat context. Failed changes restore prior settings. Avoid loading duplicate weights.

The model hub only contacts public Hugging Face repositories and their download services after a search, repository lookup or download. Check the publisher, revision and license. Select the first shard for local split models. Confirm the download list. Resume interrupted transfers under Local. Verification checks file sizes and SHA-256 before installation. Recheck the pair's memory estimate after downloading.

## First task

Copy a non-sensitive spreadsheet into Workspace and try **Summarize sheets**. Preview its plan. Verify sources and new filenames before approving creation. Background mode keeps focus in your foreground app. Desktop tasks depend on exposed controls and may need explicit permission for screenshots. Avoid forms that submit on input. Stop if the app or preview differs from what you intended.

Schedules need separate authorization for unattended creation. Plugins run with your own Windows permissions after activation. Inspect their code first. Quit from the tray to stop scheduling. Keep Data private when backing up or sharing a build. Exit before moving or uninstalling an installation.
