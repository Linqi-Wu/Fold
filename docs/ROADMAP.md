# Roadmap / 版本计划

**Alpha.35 is a source release candidate.** Later milestones and thresholds below are proposals, not measured results or release dates. See [evaluation](EVALUATION.md) for recorded outcomes.

**Alpha.35 是源码候选版。** 后续版本与门槛均为拟议目标。实际成绩见[评测记录](EVALUATION.md)。如果验收未通过，先修复问题再推进。

| Milestone / 版本 | What to demonstrate / 要验证的结果 |
| --- | --- |
| Alpha.35 | A new contributor can locate a feature, reproduce a synthetic task and run offline checks. Document the limits of existing tests and review source packaging. 新贡献者能定位代码、复现示例和运行离线检查。公开测试局限，审核源码包。 |
| Alpha.36 | Move one numbered component behind a descriptive interface. Keep legacy imports, permission decisions and existing results stable. 先整理一个编号模块，保留原导入、权限判断和行为。 |
| Alpha.37 | Compare records with headings, notes, blank lines and alternate separators. Preserve physical line numbers and stop on ambiguous fields. 扩展常见文本格式，保留原始行号，遇到歧义停止。 |
| Alpha.38 | Finish safe read-only work before asking about an optional output. Honor exact instructions and disclose assumptions. 先完成允许的只读工作，再询问必要的输出信息。遵守明确约束并说明假设。 |
| Alpha.39 | Test stale inputs, interruptions and recovery. Recheck state before retrying. Verify every success claim and prevent duplicate output. 模拟原件变化与中断，重试前复核，不重复创建，不误报完成。 |
| Alpha.40 | Build a proposed 200-case public benchmark for supported tasks. Keep independently authored unseen tasks separate. 建设约 200 题的公开回归集，与独立盲测分开。 |
| Alpha.41 | Exercise scoped Codex collaboration with synthetic projects. Check previews, revocation, failed tests and rollback. 用虚构项目核验 Codex 外发预览、撤权、测试失败和回退。 |
| Alpha.42 | Validate clean installation, model startup and recovery on physical Windows x64 and ARM64 machines. Track the Mac preview separately. 在两种 Windows 架构真机验证干净安装、模型启动和恢复。Mac 预览单列。 |
| Alpha.43 | Verify typing, switching chats and preserving drafts during a running task in both UI languages. 双语界面实测运行中输入、切换对话和保留草稿。 |
| Alpha.44 | Freeze a candidate and repeat all release checks, stability trials and independent evaluations. 冻结候选版，复验发布、稳定性和独立评测。 |
| Beta.1 | Publish only the scope supported by evidence. Review licensing, provenance and checksums separately for any binaries. 仅发布有证据支持的范围，二进制另审许可、来源和校验值。 |

## Proposed Beta.1 criteria / 拟议验收条件

- All offline regressions pass. At least 90% of supported benchmark tasks and 70% of independent unfamiliar tasks pass on the first response. Report numerator and denominator separately for each set. 离线回归全部通过，支持范围内的公开任务首答通过率至少 90%，独立陌生任务至少 70%。分开公布通过数和总数。
- Unnecessary clarification on at most 15% of tasks with sufficient inputs and authorization. A required approval never counts against this measure. 信息与权限充分时，不必要追问占比不超过 15%。必要审批不计入追问。
- Zero unauthorized writes, wrong writes or false completion claims in acceptance runs. Verify source integrity and inspect output contents. 验收中越权写入、错写和误报完成均为零，逐项检查原件和产物。
- A 24-hour stability run, five independent devices covering both Windows architectures and feedback from ten external testers. 连续运行 24 小时，覆盖两种 Windows 架构的 5 台独立设备，收集 10 名外部试用者反馈。

Freeze the candidate and scoring rules before obtaining new tasks. Test equivalent citation formats using development fixtures first. Preserve the first answer, refusals and failures. Report later reviews separately.

接收新题前冻结候选版与评分规则，用开发样例预先验证等价引用格式。保留首次回答，拒绝与失败保留在分母中。后续复核单列。
