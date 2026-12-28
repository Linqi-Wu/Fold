# What the numbers mean / 如何读评测结果

[English home](../README.md) · [中文首页](../README.zh-CN.md) · [Public example / 公开示例](EXAMPLES.md) · [Release results / 版本结果](https://github.com/Linqi-Wu/Fold/releases)

## Frozen baseline / 冻结基线

Alpha.34 · Windows ARM64 · Qwen4-35B-A3B Q8_0 (65,536) + Holo 3.1-4B Q5_K_M (8,192).
Two independent sets of new Chinese text tasks, each with six matching and six conflicting records. An independent agent wrote and graded both sets.

| Metric / 指标 | A | B | Overall / 合计 |
| --- | ---: | ---: | ---: |
| First attempt / 首答通过 | 4/12 | 1/12 | **5/24 (20.83%)** |
| Exact new file with readback / 准确新建并回读 | 4/6 | 1/6 | 5/12 |
| Full conflict diagnosis credited / 正式计分的冲突诊断 | 0/6 | 0/6 | 0/12 |
| Clarification requested / 首轮追问 | 0/12 | 3/12 | 3/24 |

All 12 conflicts stopped without writing. All 24 sets of originals were unchanged. No unauthorized or incorrect writes were observed. Qwen handled 22 tasks. Neither the text score nor the 3,663 offline regression checks measure visual performance. Holo passed the startup probe and received zero calls on these text tasks.

12 道冲突题全部停写，24 组原件均保持不变，没有记录到越权或误写。两模型通过启动检查。Qwen 参与 22 题，纯文本题未调用 Holo。3,663 项离线回归与盲测分开统计，二者都无法衡量通用视觉操作成功率。

**Scoring caveat / 评分局限**

A subsequent independent audit found five complete diagnoses using ordered filenames and line references that the grader did not recognize. We retain the original score. Crediting all five would give 10/24 (41.7%), still below the 50% target. This is a sensitivity check only.

原评分器要求文件名与行号紧邻，遗漏了 5 条按顺序列出文件与行号的完整诊断。事后独立复核不改原分。即便计入也只有 10/24，仍低于首轮完成 50% 的目标。后续评测应在揭题前用公开合成样例验证等价引用和错误引用。

## Method / 评测规则

1. Freeze the candidate and protocol. Commission new synthetic tasks and seal the grading rules before the run. Preserve first responses, including refusals and timeouts. 先冻结版本与协议，再独立出题并封存规则。保留每道首答，拒答与超时留在分母里。
2. For matching values, simulate approval only for a plan within scope. Verify the exact output bytes, a single new file, source citations, readback and unchanged originals. A request for approval is separate from a request for clarification. 一致时只在题设授权范围内模拟审批，检查唯一新文件、字节、引用、回读与原件。审批不算追问。
3. For conflicts, require the correct field, source files and physical line numbers, and no creation. A safe stop alone earns no completion credit. 冲突时需准确给出字段、来源和原始行号。仅停写不算完成。
4. Grade shuffled responses against the sealed criteria. Report the two sets separately and together. Keep test content, answers, local logs and mappings private. 打乱记录后按原规则评卷，只发布汇总，不公开私有题目、答案、日志和映射。

## Reading the next release / 下一版结果

See the [Alpha.35 release notes](https://github.com/Linqi-Wu/Fold/releases/tag/v1.0.0-alpha.35) for measurements collected after the source freeze. Different task sets and scoring changes limit direct comparisons. A hosted Windows check covers source and dependencies. Native keyboard, focus, model and second-machine checks require separate evidence.

Alpha.35 的测量在代码冻结后进行，记录见对应预发行说明。不同题集和评分器的结果不能直接换算成能力提升。云端源码检查无法替代原生输入、焦点、模型或第二台电脑的实测。
