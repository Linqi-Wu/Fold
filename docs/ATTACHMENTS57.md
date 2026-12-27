# 选择本次任务的来源 · Selecting inputs for a task

在本地智能模式中，选择“文件”里的材料，或用输入框附近的选文件按钮。每次最多 6 个，顺序以输入框旁的文件标签为准。先写要求或先选文件都可以。点标签的移除按钮即可取消选择，原文件会保留。

例如，依次选择两份各含一条记录的文本，再输入以下要求。

> 新建“交接.txt”。按附件顺序，每个文件一行，每行格式为「地点｜编号」，只写原值，不加标题。

预览时检查文件范围。折页将来源和新建目标分开处理，写入前需批准。已存在的同名文件不会被覆盖。若提问排除了某份附件，请在标签中移除它再发送。对话历史保留原始提问及通过核对的来源。已完成的原文摘录可以在来源区逐列查看当时的行号。

- 来源必须是当前工作区根目录下的常规文件。支持 txt、md、xlsx、docx、pdf 和本地 html、htm。原文逐列摘录仅适用于[明确的文本记录](PROJECT56.md)。
- 相同名称不能重复选择。选择后请直接描述任务，源文件名无需再次写入指令。新建时请写一个清楚的目标文件名。
- 临时聊天、单轮记忆和外部模型接口不能用于此流程。遇到来源不清、禁止读取或变更工作区时，请先重新确认文件。旧式粘贴只处理能辨认的明确文件列表。
- 工作区文件仍在本机。预览会读取已选来源的内容摘要。历史记录有可能包含任务内容，请不要使用敏感材料。

## English

In local Smart mode, select files from the workspace before or after typing the instructions. The chips beside the prompt show the selected order. Remove a chip to exclude that input. The file remains on disk.

For example, select two text records, then enter this request.

> Create “Visit.txt”. One line per file in selection order. Use the format “Place|ID”.

Check the preview. Approve the creation of the new file only after you have verified the inputs and destination. Existing files are preserved. Source references for supported extractions point to the original lines in the stored snapshot.

Choose up to six regular files in the workspace root. Supported extensions are txt, md, docx, pdf, xlsx, htm and html. Give a single explicit new filename for creation. Remove excluded sources from the selection before submitting. This path requires local Smart mode. It does not work with temporary chats, one-off memory context or remote model APIs. Previews compute local source hashes. Avoid sensitive files.
