# 多条件组合与写入前核验 · Build 44

在智能模式中，只放一份单表工作簿。例如，表头为编号、费用、得分、组别，三行分别为甲 20 8 东、乙 30 9 西、丙 40 11 东。

可以直接问“从表中选出两项，组别不同，费用合计不超过 60，先求得分最高，再选费用最低”。本地规划模型可以提出条件，由程序逐一核算组合，模型再核对原题和条件。自然语言有可能漏译条件，组合核算结果只作为参考。模型提出的条件不能授予文件访问或写入权限。

需要对给定条件严格求解时，在智能模式整行输入以下内容。

    组合核算 {"id":"编号","take":2,"different":["组别"],"bounds":[["费用","<=",60]],"order":[["得分","max"],["费用","min"]]}

此例共三组候选。甲乙满足条件，费用合计 50，得分合计 17。甲丙同组，乙丙超支。该命令只读，不调用模型。它只保证输入条件下的计算结果。无解时会明确说明。若有多个最优解，会给出总数并最多展示六组。省略目标时所有可行解同等优先。

| 字段 | 含义 |
|---|---|
| id、take | 唯一编号列名、固定选取数量，均必填 |
| bounds | 各列合计与常数比较，支持小于、小于等于、等于、大于等于、大于 |
| order | 按给定顺序逐项比较列合计，min 为小优先，max 为大优先 |
| where、different | 各行都须满足的列值相等条件、逐列互异要求 |
| must、skip、conflict | 必选编号、排除编号、不允许共存的编号对 |
| window | 开始列、结束列、所需最小间隔分钟数。同日时段，端点相接且间隔要求为零时允许 |

上限为 40 行候选、24 列、40,000 个组合，合计数字最多 10 位整数及 6 位小数。输入材料还受工作区大小和安全检查约束。无法完整求解时请缩小候选表。不要在工作簿中放公式或敏感信息。

## 写入前核验

对于智能工作区单文件任务，审核通过后才会准备成品。折页复查来源、计划、批准记录、正文以及实际待写文件，在保存前再次比对，暂停续跑和视觉确认也适用。确定性计算会复算。表格区分数字和字符串，空字符串按空单元格处理。PDF 忽略排版空白。只允许新建同名不存在的文件。旧版本未完成、缺少核验记录的写入需要重新发起。

该检查能发现记录变化和内容不一致，无法证明模型对任意文字的理解正确。校验值和记录存放在本地，无法防御能同时改写全部工作流数据的攻击者。旧版其他写入路径沿用原有检查。

## English

Use Smart mode with one small, plain worksheet. The read-only Chinese command above evaluates a supplied contract without inference. Enter literal column names. Filtering, required or excluded IDs, pair conflicts, distinct groups, same-day time windows, total bounds and ordered objectives are supported. Search stops before starting if more than 40,000 subsets would be required. Natural-language suggestions remain advisory.

Smart single-file tasks check the approval, evidence, destination and rendered bytes before creation and on resume. Deterministic operations are recomputed. Other tasks still depend on model interpretation. Existing files are never overwritten by this route.
