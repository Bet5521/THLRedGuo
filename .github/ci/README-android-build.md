# Fork 的 Android 构建说明

本目录沿用上游 `never88gone/THLRedGuo` 的 CI 脚本，未改变构建逻辑。

## 触发 Android 构建

`build-flutter.yml` 在本 fork 中增加了提交标记 `[android-only]`：

- 提交信息包含 `[android-only]` 并推送到 `main` 时，只运行 `android` job；
- `windows` / `ios` / `macos` / `release` job 会跳过，避免依赖专用 macOS runner；
- 不带该标记的常规提交保持上游行为（运行全部 Flutter 平台）。

也可在 GitHub 网页的工作流页面手动触发 `workflow_dispatch`，并将 `target_platform` 选为 `android`。

## 签名说明

若仓库未配置 `ANDROID_KEYSTORE_BASE64` 等发布签名 Secrets，构建脚本会降级为 debug 签名，产物仅供测试。
