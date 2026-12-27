# 重新核验交付文件 · Recheck a delivery

打开原对话，选中已批准并完成的原文新建任务，在任务详情中点击 **重新核验**。首次配置时也可使用，无需启动模型。仅支持本地固定磁盘上当前工作区直接存放的单个 TXT 或 Markdown 原文文件。另起文件名并重新审批后创建的原文也可以核验。

**本次核验** 会显示核验时间和结果。内容一致表示当时读到的字节与交付记录相符。同名文件也可能已经更改。找不到文件时仅说明原位置没有文件，折页不会到别处搜索。核验不可用或超时时，请检查原对话、文件是否被占用和存储位置，再手动重试。结果只代表核验当时的状态，不会持续监控。

打开对话不会自动核验。按钮只读这一份成品，上限为 16 KiB。存档证据不足、链接、需要下载的云占位文件和不支持的文件类型都不能据此确认。此操作不会读取输入来源、展示修改后的正文、调用模型、上传、覆盖或恢复文件，也不会重写历史交付记录。

## English

Open the original chat, select the completed and approved task, and choose **Recheck file** in its details. This works during first setup without models. It covers one TXT or Markdown file created from exact text directly in the current workspace on a fixed local Windows drive. Files created after a new name and fresh approval are eligible too.

The timestamped result compares the bytes read at that moment with the delivery record. The same name can have different contents. A missing file means only that it could not be found at the original location. Fold does not search elsewhere. If unavailable or timed out, check the original chat, storage location and file locks before trying again. Results are snapshots.

Opening history does not trigger a check. Fold reads at most one output of up to 16 KiB. It cannot confirm files with insufficient evidence, links, online-only placeholders or unsupported formats. Rechecking never reads the input documents, displays changed contents, calls a model, uploads data, writes or restores files, or revises the original delivery record.
