# 选定原件后查证 · Checking values in selected files

Windows v0.62

在智能模式中问「那份资料里的通行码是什么？」。如果来源不明确，请点「选择来源」，选中正确的文件，核对并重新发送。折页会保留待确认的草稿。请求未成功提交时，可以修改选择或修改问题。草稿恢复不会触发自动发送。

- 对单份原件提问，例如「谁是这份报告里的负责人？」或「这份记录的班次和编号是什么？」。查证通过后依次给出对应的原值。
- 对多份原件提问，例如「每份文件的编号是什么？」。逐行显示文件名和原值，保留选择顺序和前导零。展开「来源」可核对原件与行号。
- 指代单份原件却选择多份，或者指定数量与实际选择不符时，请修正问题或附件。限制尚未解除时，选择附件不会覆盖原来的限制。

此功能适用于手动选定的 1 至 6 份 TXT 或 Markdown 文件。每份原件应只有一条记录。每行用冒号分隔字段名和原值，可带简单的 Markdown 列表符。支持明确指定 1 至 6 个字段。英文标签只忽略大小写。不会自动把「经理」替换为「负责人」。原件缺字段、重复或内容改变时，折页会暂停或要求重新核对。支持的重复字段可按原文行选择。

目前的文字规则不能覆盖所有表达。叙述性文章、跨文件比较、排序、汇总、改写和写入请求仍由其他流程处理。普通选取文件不会授予写入或发送权限。单份原件可再次手动选择，沿用上轮来源仍要求至少两份可核验的原件。

## English

In Smart mode, ask “What is the reference number in this document?” If Fold asks for a source, choose the file, review your draft and send it again. To check several records, ask “List the reference number for each attachment.” Each new single-field result across files includes the filename. Open Sources to verify the original line numbers.

Choose one to six text or Markdown files, each with one record and one label and value per line, separated by a colon. Ask for up to six exact labels. English labels are case insensitive. A missing value or conflicting entry requires review. Replace a stale selection if the original has changed.

These rules cover direct lookups. General prose, comparisons, calculations, custom formats and write requests have separate workflows. Selecting files grants no permission to send or overwrite anything.

## Checks

The public field tests exercise the grammar and original line checks in memory. On Windows the execution tests use the local controller and disposable histories. The UI tests simulate the message bridge. These checks do not measure live model performance.
