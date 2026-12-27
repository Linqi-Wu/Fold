# v0.54 · 分布式评测与版本校验 / Distributed checks and core verification

## 评测流程

协调端先冻结源码，再从同一份清单生成任务。工作节点只接收计算模块、两份公开合成测试、运行脚本、任务清单及许可证。无需用户资料、模型、浏览器或在线服务。这里的分片只测表格计算。模型、桌面、安装与独立盲测要另行记录。

以下示例在 Python 3.12 下运行。协调端从源码根目录生成一个全新任务，压缩包及评测目录应选用未占用的名称。

```text
python -I -S -B -X utf8 scripts/grid54.py prepare ../Fold-v0.54-source.zip ../public.zip sample-run-54 --workers 3 --reserve
```

通过可信渠道记录输出的 zip、job、source 和 core 摘要。先核对 ZIP，再在隔离、无凭据、断网的新目录解压。命令中的 JOB 替换为 job 摘要。下例将三组分给云端，留一项在另一个系统核对。也可让不同主机分别执行 worker 0、1、2。不要在跑过 pool 的节点上重复跑同一分片。

```text
python -I -S -B -X utf8 scripts/grid54.py pool JOB cloud
python -I -S -B -X utf8 scripts/grid54.py worker JOB 3 local
python -I -S -B -X utf8 scripts/grid54.py merge JOB summary.json cloud/shard-00.json cloud/shard-01.json cloud/shard-02.json local/shard-03.json
```

协调端在干净的同一份解压目录中合并。也可以直接把 pool 输出的完整 JSON 数组作为一份回执文件。仅传回结果文件，不能把远端程序复制回本地执行。每个分片在执行前独占创建首次记录文件。保留原始记录，不覆盖重试。重试要另建批次。缺项留在分母内，失败、异常、跳过均不通过。重复分片、混版、校验不符会拒绝合并。摘要仅检测内容一致性，无法认证远程主机身份，需独立可信的传递渠道。若有多个节点重跑同一分片，应保留每次原始回执并分别审查。

## 版本校验与同步

Windows 日用与独立构建共用 package28 的文件清单。构建时核对两个 C# 版本、Python 版本和共用程序文件。下列命令导出只读清单，并对照日用应用目录。差异报告只列程序文件名，不扫描历史和权重。

```text
python -I -S -B scripts/core54.py --snapshot ../core.json --app ../Daily --report ../compare.json
```

日用开发目录升级前正常退出程序。使用受信任的上一版本 src/fold 目录和分别保存的旧、新核心摘要。下列示例默认只生成预览。核对变更和本地差异后，加 --apply 才会备份并应用。用相同来源、摘要和备份目录改为 --rollback 可恢复本批次的改动。旧版缺少的新增文件只有在内容未变化时才会移除。保留两份源码、备份及记录。异常退出后先检查状态再恢复。逐文件替换并非整个目录同时切换，操作过程中保持程序关闭。

```text
python -I -S -B scripts/sync54.py ../old/src/fold ../Daily ../recovery --previous-sha OLD --target-sha NEW
```

此工具只管理开发目录的共用程序文件。宿主 EXE、运行时、双模型、账户和用户数据不在通用同步命令范围内。独立安装版请使用对应架构的新安装程序，不要在安装目录做增量替换。

## English

Prepare a frozen public job from the reviewed archive with the first command. Share its digest separately. Verify the archive before opening it in an offline disposable host with Python 3.12 and no credentials. The pool uses three processes on one host. Per-index workers also run on separate hosts. With the reserve option the last case is assigned to an additional worker. Replace JOB with the commitment and merge the original JSON receipts using a trusted local copy. Only a complete, nonduplicated set of passing results succeeds. Checksums detect drift, not the identity of a worker. Keep first attempts and assign retries fresh run IDs.

Use core54 to compare the daily program and standalone source payload without examining private state. Close Fold before applying or restoring a development core. Check both release digests, preview sync54, then use --apply or --rollback with the same arguments. Keep the source trees and recovery folder. The transaction protects each file and checks for changes before restoring it. Host executables, models and account data remain separate. Use the normal installer for standalone packages.
