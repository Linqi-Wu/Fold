# 折页 42 · 结果复核与澄清

Windows 本地「智能选择」仍使用一台规划模型和一台视觉模型。只把本次允许读取的材料放在单独工作区。模型不能添加权限。所有新文件仍需明确的文件名和审批，目标被占用时会停止。不要把个人账号、密钥或敏感材料放入测试目录。

## 如何使用

将班次或设备使用记录放在小表中，确保开始与结束两列为同一天的 24 小时时刻字符串。在智能选择中输入“合并上午 08:00 至 11:00 的重叠使用时段，列出合并区间及分钟数”。程序会为符合条件的表格计算统计窗口内的区间并集，按类型提供候选值。跨日和日期不清晰时请先拆分。固定时差工具仅处理两个显式 UTC 偏移，不处理真实地区的夏令时。

要新建工作簿，请写明输出名及列顺序，例如“按当前材料计算各区域可用量，另存为库存.xlsx，列名用「区域」「可用量」。”检查审批卡的来源与目标。程序先核对计划、证据及输出格式。对自由生成且含数字的表格，再用同一规划模型发起不含初稿、候选值或原计划的核算请求。两份结果必须逐行逐列一致。明确支持的确定性换算和汇总直接执行本地工具。输出前核对来源，文件独占创建并回读。

若显示“待澄清”，程序尚未写入。按提示补全口径、时间范围、分组规则或所缺数值，连同原要求另提一项新任务。继续旧任务不会重新抽取答案。新任务需要单独审批。只读题可以把问题作为答复返回。问答或既有显式命令的处理范围见[上一版说明](REASONING41.md)。

## 已知限制

- 模型可能两次犯同样的错误。确定性计算提示也可能被忽略。复核不能保证内容符合事实。
- 句数、分隔符、字段、追问等检查只覆盖能识别的表达。解释性文本和缩略语可能误报。材料若有歧义请人工核对。
- 视觉保存操作限于隔离的本机预览。只有执行到视觉确认步骤时才调用第二个模型。预览成功不代表文案正确。
- 建议仅使用可丢弃的合成样本内测。请人工复核财务、时间和数量等关键结果。

## English

Windows Smart mode supports local workspace tasks with an approved create-only output. A bounded decimal parser checks explicit equations. Time tools clip and merge same-day intervals and convert two fixed UTC offsets. For generated numeric workbooks the planner makes a fresh calculation without the draft. Disagreement pauses the task before writing. Submit a new request with the missing constraints and review its approval separately. Direct local conversions skip model recounts. Shared model errors are possible. Keep a person in the loop.

For independent comparisons, seal a new 12-task G split and its key separately. Freeze both source trees, the runner, model profiles and approval policy before opening G. Reuse byte-identical files in clean workspaces. Keep refusals, pauses, errors and wrong content in the denominator. Only release the key after all first attempts are sealed. Report prior-task replays separately. The harness exercises the Windows controller and isolated files, with an offline Edge preview for visual cases.
