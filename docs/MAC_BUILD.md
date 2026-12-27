# Fold 37 · Developer signing kit / 开发者签名包

此包给获得项目授权的 Mac 发布人员使用，不是测试者安装包。不含证书、密钥或模型权重。默认检查不会使用 Apple 服务。请从可信渠道核对外层 ZIP 的 SHA-256，再解压进入 Fold-37-Developer-Kit。包内校验码仅用于检查传输完整性。

## 先检查条件

在配置了 Xcode 命令行工具、notarytool、stapler 和 Python 3.10 及以上版本的 Mac 上执行。签名机可以与 Catalina 测试机分开。

```sh
python3 mac_release.py inspect
python3 mac_release.py preflight
```

inspect 仅在临时目录检查校验码、路径、权限与双架构文件。preflight 只检查可用工具和有效的 Developer ID Application 身份数量。没有有效身份时，请由开发者团队持有人在 Apple 后台核实会员与证书状态。请不要在聊天、仓库或构建参数里提供密码和私钥。

- [Apple 开发者证书说明](https://developer.apple.com/help/account/certificates/create-developer-id-certificates)
- [macOS 代码签名](https://developer.apple.com/documentation/xcode/creating-distribution-signed-code-for-the-mac/)
- [Apple 公证流程](https://developer.apple.com/documentation/security/customizing-the-notarization-workflow)

## 签名与公证

先由授权人员在签名机钥匙串中配置 Developer ID Application 证书及其匹配的私钥。按 Apple 说明配置 notarytool 的钥匙串配置名称。以下命令只使用团队 ID 和配置名称。将 TEAMID1234 和 FoldNotary 替换为自己的值。团队内有多个有效身份时，使用 --identity 指定所选证书的本机指纹。

```sh
python3 mac_release.py preflight --team TEAMID1234
python3 mac_release.py sign --team TEAMID1234 --work ../Fold37-build
```

签名步骤使用新的空目录，联系 Apple 时间戳服务，先对原生库和推理引擎签名，再对应用签名，启用 Hardened Runtime。逐项核验开发者团队、签名类型及时间戳。通过无窗口自检后创建并签名磁盘映像。此时 pending.dmg 仅用于公证，不可作为发布包。

下一步会把签名后的应用镜像提交给 Apple，只有在获得发布授权并检查内容后执行。

```sh
python3 mac_release.py submit --team TEAMID1234 --work ../Fold37-build --profile FoldNotary --submit-to-apple
```

已有提交编号且等待超时时，用 resume 替代 submit，其余参数不变，避免重复上传。同一份镜像不可更换团队或修改后续传。若 Apple 拒绝，按 Apple 文档在本地用 notarytool log 检查报告并修复后重建。不要把未脱敏日志发给测试者。

只有 Apple 返回 Accepted、票据已附加并通过验证、镜像完整性检查通过，且镜像和只读挂载的应用均通过 Gatekeeper 评估，才会生成 release 目录。目录包含最终 DMG、附票后的 SHA-256 与验证记录。流程不自动公开发布。请在真实下载路径和干净用户环境中继续验收。

## 源码构建

已拿到开发者签名包时可直接进行以上检查。如需从源码重建，请在源码根目录使用 Python 3.12、Xcode 和 CMake 3.31，使用未占用的输出目录。第一步会下载 macos/artifacts.lock 固定的公开依赖。

```sh
python3.12 -B scripts/mac_prepare.py ../fold-mac-cache --fetch
python3.12 -B scripts/mac_bundle.py ../fold-mac-cache ../Fold-stage --kit ../Fold-dev
```

## English

This is a developer kit, not an installer. Verify the outer ZIP using a trusted digest and work from its extracted folder. Use a Mac with current Xcode tools, Python 3.10+, an authorized Developer ID Application identity and a notarytool Keychain profile. No credentials belong in the kit. Run inspect and preflight first. Substitute your team ID and profile in the commands above. Signing uses a secure timestamp. Submission to Apple is a separate explicit action. Resume an existing submission after a timeout. Only the final release directory contains a distribution candidate. Do not distribute pending.dmg. Verify the real download on fresh Intel and Apple silicon machines.

The prebuilt kit uses a universal native launcher, CPU servers, CPython 3.12 and PyObjC. The project retains the two roles in both resident and serial modes. The private Windows cross-build uses Zig 0.14.1 and a local build of the JetBrains HFS writer at 48284c0071ae with explicit POSIX modes and a root Applications link. The native macOS rebuild and Apple release steps require actual Mac validation. The standalone developer kit only needs the signing workflow above.

The offline --self-test of the packaged executable opens no window and downloads no models. For manual developer UI checks --secondary-test exits without a window if no suitable nonprimary screen exists. It disables handoffs and model actions. Never weaken system protections for testing.
