# Fold v0.52 · Smart local routing / 本地智能路由

智能模式将业务术语、明确否定的动作与操作请求分开判断。只有本地模型使用受限的工作区计划。业务术语判断不授予操作权限。如果用户指定来源，折页仅选择相应材料。请把待处理文件放在独立的工作区中，检查拟读取的文件和唯一的新建目标。拒绝写入、文件变化、复算分歧或条件未明确时，请先检查任务状态再决定是否继续。

表格复核按原表字段和状态分组，保留取消、待核等不同状态，避免直接混算。明确指定列名、次序与计价口径的部分工作簿还可独立核对去重数、取值范围、数量和金额。不支持的表格继续走模型复核。回读仅能核对写入内容，最终仍需用户确认业务含义。

Smart mode limits contextual interpretation to local, source-bound workflows. Explicit sources narrow the scope. A write needs a named destination and approval. Supported tables get additional checks for distinct values, ranges and item or package prices. The app distinguishes an independent calculation from a file readback. Review business conclusions before using them.

Run the offline tests with `python scripts/test.py`. No blind tasks or model weights are included in this source archive.
