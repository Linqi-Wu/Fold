# 智能选择 · 可核验任务 / Smart workspace tasks

## 43.1 修正版

智能模式可以直接核算有限库存下的最少件数组合、同单位矩形的最大整数等比缩放和最多回绕一次的计数器变化量。直接计算仅限明确约束，库存列应标明可用数，缩放要求禁止旋转且单位为毫米，计数表须有明确的起止列、回绕上限、有效记录及输出列名。新建文件仍要审批和回读。工作区里另有说明、单位混用、表格不完整或筛选条件有歧义时，请分开核对。

The 43.1 maintenance build checks bounded item counts, uniform integer scaling in millimetres without rotation, and single-wrap meter increments. These pure calculations run locally when the inputs match the supported constraints. Approval and readback still apply to new files.

## 试用步骤

将合成文件单独放入工作区，选择「智能选择」。例如“根据「借用.xlsx」核对同一时刻的占用峰值，整理进「占用说明.txt」。”批准时检查来源和新文件名。若材料有歧义，点「补充条件」说明判断标准。只读任务手动继续，创建文件前再次审批。用户补充保存在本机任务记录，不能更换文件或扩大操作范围。补充最多三次，每次 360 字，任务总长 1600 字。源文件变动、原审批失效或同名目标出现时停止。

未指定来源的智能请求仍可使用工作区根目录中至多六个非隐藏支持文件。请移走不相关文件。显式引用建议同时写出来源动词、中文引号和输出动词。外部发送、覆盖和执行命令不属于这个流程。

同日时段使用开始计入、结束释放的规则。库存按原行序计算整数净变动。分配仅在用户指定最大余数法、总数及可识别权重时生成核对数据，余数并列需要可判定的次序。适用于单个简单工作表。多日、分组、部分行、单位换算或含特殊例外时，核算数据可能不适用。模型负责解释和交叉检查。程序检查部分明确的行数、开头、表头、算式和单值要求，无法证明所有自然语言结论。回读仅证明保存内容一致。

## English

In Smart mode use a clean folder of synthetic inputs. For Chinese tasks name the sources and the new file in quotes with explicit read and creation verbs. Check the plan before approving. Without named inputs Smart mode may include up to six supported files from the workspace root. Remove unrelated material first.

Use **Clarify** on a paused task to add facts without changing the files or actions. Resume a read-only plan manually. A write needs a new approval. Replies are stored locally. At most three replies of 360 characters fit within the overall 1,600-character limit. Changes to inputs and target collisions block execution.

Checks include same-day half-open peak usage, running signed balances and largest-remainder quotas on a single table. Calculations assume the full table unless stated otherwise. Unrecognized columns, filters and exceptions require human review. Format checks and readback cannot certify all factual claims. The planner reviews text locally. The visual model verifies the requested save preview only.
