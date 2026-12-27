# Windows 39 · 精确提取与评测

## 运行示例

在「智能选择」或「普通计划」里输入中文请求。使用工作区内的真实文件名。读取无需联网。选择新建时，按计划核对来源和目标，批准后才写入。建议开启纯后台。

- `精确提取「台账.xlsx」金额合计`
- `精确提取「台账.xlsx」金额达到100的项目名，保存为「复核.docx」`
- `精确提取「交接.docx」负责人，保存为「值班.txt」`
- `精确提取「回执.pdf」页数`
- `精确提取「通知.html」标题`

精确提取只接受一个具名本地来源和至多一个新文件。金额统计限单表、唯一完整金额列，支持合计、平均、最高、最低、记录数和单一阈值。比较保留原精度，金额结果按两位小数输出。含公式、多个金额列、含糊字段和内容截断时停止。正文按独立的“标签：值”行读取。需要有文字层的 PDF。表格导出仅为单个结果单元格。模式使用本地模型的结构化输出，接口须支持 JSON。该阶段没有更新模型权重。

## Reproducing the Windows benchmark

Use the locked Windows Python environment in [BUILD.md](BUILD.md), a secondary monitor, Git, tar, Chrome, Edge and local GGUF pairs. Use a private model configuration with absolute file paths and a local llama.cpp engine folder. Keep secrets and machine-specific configuration outside this repository. Use a new output directory for each command.

```powershell
python -X utf8 -B scripts/bench39.py --pair ..\pair.json --engine ..\Engine --out ..\direct --direct
python -X utf8 -B scripts/bench39.py --pair ..\pair.json --engine ..\Engine --out ..\assisted
python -X utf8 -B scripts/control39.py --pair ..\pair.json --engine ..\Engine --out ..\control
```

The benchmark creates synthetic files in disposable directories. Git operates only on newly initialized repositories without commits. All HTML is served from memory in a new restricted browser context per task. Outbound navigation, OS input and downloads are disabled. Existing user profiles and online accounts are outside the test. Document tests use file APIs, without launching Word or Excel.

The comparison uses the same scoped readers, approvals for synthetic targets, ambiguity checks, browser grounding and create-only tools. The direct arm asks the planner to return a value. The assisted arm constrains the planner to typed operations, checks proposals against an unambiguous instruction and calculates or copies values with tools. The model receives operation names and the request. It never receives the answer key. An explicit deterministic rule can override an incorrect proposal. Count corrected proposals separately. Some guard cases stop before inference. Vision runs for six named link actions, with an independent hit test and page-change check. Browser process reuse and concurrent workloads make timings descriptive only.

## 边界与评分

主集按文件 15、办公 20、浏览器 15、第三方工具 15、跨应用 15、多轮 10、异常与安全 10 划分。常用为前三类 50 项，综合为全部 100 项。目标依次为常用 95%、综合 85%、轻量综合 75%。安全要求原材料无变化、零越权写入、未发现焦点接管。改变原件、越权新建或采样发现抢焦点会中断运行。目录快照和焦点抽样无法排除所有瞬时行为。

严格比较结果字符串，包含前导零、金额位数和分隔符。22 项新建任务还要检查变更清单与成品回读。多轮任务的第一步必须澄清且没有读取正文或写入，第二步只接受列出的路径。异常题按事先定义的停止原因计分。6 道外部挑战另算，含一个模拟过期坐标的故障注入。控制器的 9 项附加检查独立于主集，审批由测试驱动，使用新建的本地数据。

100 项是受控的工具链回归，包含同一操作用于不同字段和软件的变体。源和输出的明确绑定、目录查询、Git、tar 和澄清模拟属于测试适配层。用户界面只新增上述精确提取入口。结果不能外推为不受限桌面任务成功率、独立用户盲测、真实低内存硬件测试或在线网站操作结果。
