# v0.54 · 分布式评测与版本校验 / Distributed checks and core verification

## 评测流程

协调端先冻结源码，再从同一份清单生成任务。工作节点只接收公开清单中的模块、合成测试、运行脚本、任务清单及许可证。这些分片覆盖意图识别、文件选择、结果核验和表格计算等功能。无需用户资料、模型、浏览器或在线服务。模型、桌面、安装与独立盲测要另行记录。

协调端和工作节点都接受 `v0.54`、`v1.0.0` 等发布版。Alpha 版须在三段版本号后加 `-alpha.N`，其中 N 为 1 至 9999 的整数，不加前导零。版本号只使用半角数字。节点独立校验完整版本号，无需复制协调端的 `core54.py`。

以下示例在 Python 3.12 下运行。协调端从源码根目录生成一个全新任务。请把 `SOURCE_ZIP` 换成本次构建的 `Fold-版本号-source.zip` 实际路径，把 `sample-run-01` 换成本批次独有的任务编号。输出压缩包及评测目录应选用未占用的名称。

```text
python -I -S -B -X utf8 scripts/grid54.py prepare "SOURCE_ZIP" ../public.zip sample-run-01 --workers 2 --reserve
```

通过可信渠道记录输出的 zip、job、source 和 core 摘要。先核对 ZIP，再在隔离、无凭据、断网的新目录解压。命令中的 JOB 替换为 job 摘要。下例在一台主机上用 pool 并行执行分片 0 和 1，预留分片 2 含最后一项，可在另一台主机执行。也可让不同主机分别执行 worker 0、1、2。同一批次内每个分片只执行一次。

```text
python -I -S -B -X utf8 scripts/grid54.py pool JOB pool-results
python -I -S -B -X utf8 scripts/grid54.py worker JOB 2 reserve
python -I -S -B -X utf8 scripts/grid54.py merge JOB summary.json pool-results/shard-00.json pool-results/shard-01.json reserve/shard-02.json
```

协调端在干净的同一份解压目录中合并。也可以直接把 pool 输出的完整 JSON 数组作为一份回执文件。仅传回结果文件，不能把远端程序复制回本地执行。每个分片在执行前独占创建首次记录文件。保留原始记录，不覆盖重试。重试要另建批次。缺项留在分母内，失败、异常、跳过均不通过。重复分片、混版、校验不符会拒绝合并。摘要仅检测内容一致性，无法认证远程主机身份，需独立可信的传递渠道。若有多个节点重跑同一分片，应保留每次原始回执并分别审查。

## 版本校验与同步

Windows 日用与独立构建共用 package28 的文件清单。源码归档名、Windows 安装包名和安装标记取自 `first_run32.py` 的 `VERSION`。升级时请同步两个 C# 程序的版本和 `Deployment/setup.manifest` 中的 `assemblyIdentity`。四段数字版本的末段使用 Alpha 序号，正式版缺少的段补零。运行 `python -B scripts/release.py` 可检查这些版本，无需构建安装包。

下列命令导出只读清单，并对照日用应用目录。差异报告只列程序文件名，不扫描历史和权重。

```text
python -I -S -B scripts/core54.py --snapshot ../core.json --app ../Daily --report ../compare.json
```

日用开发目录升级前正常退出程序。使用受信任的上一版本 src/fold 目录和分别保存的旧、新核心摘要。下列示例默认只生成预览。核对变更和本地差异后，加 --apply 才会备份并应用。用相同来源、摘要和备份目录改为 --rollback 可恢复本批次的改动。旧版缺少的新增文件只有在内容未变化时才会移除。保留两份源码、备份及记录。异常退出后先检查状态再恢复。逐文件替换并非整个目录同时切换，操作过程中保持程序关闭。

```text
python -I -S -B scripts/sync54.py ../old/src/fold ../Daily ../recovery --previous-sha OLD --target-sha NEW
```

此工具只管理开发目录的共用程序文件。宿主 EXE、运行时、双模型、账户和用户数据不在通用同步命令范围内。独立安装版请使用对应架构的新安装程序，不要在安装目录做增量替换。

## English

Replace `SOURCE_ZIP` with the path to this build's source archive and `sample-run-01` with a unique run ID. Source and installer names use `first_run32.VERSION`. When upgrading, keep both C# versions and the setup manifest's `assemblyIdentity` in sync. Run `python -B scripts/release.py` to check them without building an installer.

Prepare a frozen public job from the reviewed archive with the first command. Both the coordinator and standalone workers accept two- or three-part releases and three-part versions with an `-alpha.N` suffix. Use ASCII digits and an alpha number from 1 to 9999 without leading zeros. Share the digest separately. Verify the archive before opening it in an offline disposable host with Python 3.12 and no credentials. The example uses two pool processes on one host. Individual workers can also run on separate hosts. With the reserve option the last case is assigned to an additional worker. Replace JOB with the commitment and merge the original JSON receipts using a trusted local copy. Only a complete, nonduplicated set of passing results succeeds. Checksums detect drift. Worker identity requires independent verification. Keep first attempts and assign retries fresh run IDs.

Use core54 to compare the daily program and standalone source payload without examining private state. Close Fold before applying or restoring a development core. Check both release digests, preview sync54, then use --apply or --rollback with the same arguments. Keep the source trees and recovery folder. The transaction protects each file and checks for changes before restoring it. Host executables, models and account data remain separate. Use the normal installer for standalone packages.
