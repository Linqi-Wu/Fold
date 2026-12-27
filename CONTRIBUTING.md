# Contributing / 贡献说明

1. Use the Windows environment in [BUILD.md](docs/BUILD.md). Add a focused test for each behavior change. Use synthetic inputs, a temporary directory and local mocks.
2. Keep tool identities, file paths and permission checks independent of translated display labels. Add both languages when changing visible UI. Check narrow layouts and preserve unsent inputs.
3. Add new public files to release-files.txt in sorted order. Review the diff by hand. Keep model files, local output and private state outside the repository. Record external code provenance and preserve its original license.
4. Run scripts/build.py before proposing a change. Confirm native tests use a verified non-primary display. Include only sanitized results. Publication is a separate maintainer action.

请为改动补充离线测试。新增文案需覆盖中英文，界面标签不能代替动作标识。新增文件应明确列入 release-files.txt。涉及外部代码时保留许可和来源。可见测试窗口仅放在已验证的副屏。请勿提交个人数据或本机运行产物。
