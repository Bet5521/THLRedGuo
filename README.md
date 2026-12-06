# 糖葫芦Haw (THLRedLook)

<p align="left">
  <a href="https://github.com/never88gone/THLRedGuo/stargazers"><img src="https://img.shields.io/github/stars/never88gone/THLRedGuo?style=flat-square&logo=github&color=e02424" alt="GitHub Stars" /></a>
  <a href="https://github.com/never88gone/THLRedGuo/network/members"><img src="https://img.shields.io/github/forks/never88gone/THLRedGuo?style=flat-square&logo=github" alt="GitHub Forks" /></a>
  <img src="https://img.shields.io/badge/Platform-Android%20%7C%20iOS%20%7C%20iPadOS%20%7C%20tvOS%20%7C%20HarmonyOS%20%7C%20Windows%20%7C%20macOS-blue?style=flat-square" alt="Supported Platforms" />
  <a href="https://flutter.dev"><img src="https://img.shields.io/badge/Flutter-3.44+-02569B?style=flat-square&logo=flutter&logoColor=white" alt="Flutter SDK" /></a>
  <a href="https://testflight.apple.com/join/rkvvdp7J"><img src="https://img.shields.io/badge/TestFlight-Public%20Beta-black?style=flat-square&logo=apple" alt="Apple TestFlight" /></a>
  <a href="https://t.me/tanghulutvos"><img src="https://img.shields.io/badge/Telegram-Group-26A5E4?style=flat-square&logo=telegram&logoColor=white" alt="Telegram Group" /></a>
</p>

> **Fork 说明**：本仓库（`Bet5521/THLRedGuo`）同步自 [`never88gone/THLRedGuo`](https://github.com/never88gone/THLRedGuo)，增量内容为「平台支持结论 + 独立接口化方案与校验工具」。上游功能代码（`lib/` / `assets/sources/` / `tvos/` / `harmonyos/`）保持原样，未做修改。

## 项目定位

> ⚠️ **免责声明**：本项目仅供编程技术交流与跨平台/原生客户端架构研究（Flutter / Apple tvOS / HarmonyOS NEXT），严禁用于商业牟利或侵权用途。本软件为纯本地端侧播放工具，不存储、不分发任何音视频资源，网络请求与数据解析均在设备端完成。

**糖葫芦Haw**（`THLRedLook`）是一款基于 **Flutter + Apple tvOS 原生 + HarmonyOS NEXT 原生** 打造的全平台独立短剧聚合播放器。应用无需注册或登录，网络请求与规则解析由端侧独立 JS 引擎驱动，媒体硬件解码与解密均在设备本地完成，无需中转服务器。

内置官方标准短剧源 `assets/sources/hongguo.js`。数据源脚本与应用源码持续同步维护更新，所有网络请求与解析在端侧直接驱动。

---

## 🧭 本 Fork 增量：iPad / 安卓支持结论 与 独立接口方案

### 结论速览

| 问题 | 结论 |
| :--- | :--- |
| 支持 **iPad** 吗？ | ✅ 支持。iOS/iPadOS 是正式 Flutter 交付目标；TestFlight 明确标注 iOS/iPadOS/tvOS；`ios/Runner/Info.plist` 为 iPad 单独声明四向旋转；支持原生画中画、后台续播、iCloud 进度同步与 AirPlay 投屏。 |
| 支持 **安卓手机** 吗？ | ✅ 支持。Flutter + NDK 输出 APK/AAB，覆盖手机/折叠屏/Android TV；`minSdk = flutter.minSdkVersion`，Android 7.1 安装问题已修复（Issue #2）。老款 Android TV 的硬解卡顿仍有已知短板。 |
| 能改成**独立接口**、避免频繁更新 APP 吗？ | ⚠️ **核心接口可以，全功能不行**。项目本就把 `home/category/search/detail/play` 放在端侧 JS 插件里，可通过 HTTP(S) URL 远程导入，源变更无需重新发版；但账号登录/追剧同步/弹幕/榜单/推荐流被 SHA-256 绑定到安装包内置脚本，远程换源后会失效。 |

### 怎么用「独立接口」免发版更新

1. 把接口脚本托管到稳定的 HTTPS 地址，URL 必须以 `.js` 结尾；
2. 维护一份 `manifest.json`，记录脚本地址、`version`、`sha256` 与变更日志；
3. 在 APP 内「设置 → JS 数据源插件管理 → 网络订阅导入」输入脚本 URL，导入并启用；
4. 源更新时只改脚本 + 清单，**递增 `meta.version`**（否则官方源 `hongguo` 重启后会被包内版本覆盖）；
5. 用 `tools/verify_source_manifest.py` 校验版本、哈希、元数据与文件名规则。

> 注意：步骤 3 仍需用户手动导入一次。若要做到 APP 自动检查更新，需要改造客户端信任模型（签名清单 + 公钥校验），属于高风险变更，本 Fork 仅提供方案分析，未实施。

📖 完整证据、平台差异、风险边界与方案对比见：
- [平台支持与独立接口可行性分析](docs/PLATFORM_AND_API_ANALYSIS.md)
- [独立接口托管与导入指南](docs/INDEPENDENT_API_GUIDE.md)
- [清单 JSON Schema](docs/source_manifest.schema.json) · [清单样例](docs/examples/source_manifest.example.json)
- [清单校验器](tools/verify_source_manifest.py) · [校验器测试](tools/test_verify_source_manifest.py)

### 🤖 Android 正式签名构建（GitHub Actions）

本 Fork 提供独立工作流 `.github/workflows/android-build.yml`，可产出**正式签名、内置源完整可用**的 APK：

- **源签名配置**：构建时由境外 Actions runner 从上游官方公开 Release 的 APK 中提取真实 `id` / `material`（`assets/flutter_assets/assets/sources/hongguo.js` 内的 `builtInConfiguration`），注入到内置源后再编译。因此在线播放/账号等功能不需要手工注入配置。
- **APK 签名**：使用仓库预置的 Android 发布签名（keystore + key.properties），构建后通过 `apksigner verify --print-certs` 校验，非 debug 包。
- **触发方式**：推送 `main` 或在 Actions 页手动运行 `Android Only Build (Fork)`。
- **产物**：构建成功后自动发布到 Releases，tag 形如 `android-fork-<构建号>`，含 arm64-v8a / armeabi-v7a / x86_64 三种 ABI 的 APK。

> 说明：源签名配置仅从**上游公开发布的 APK** 中提取并复用，不在仓库内明文存储；Android 签名材料为本 Fork 自持的发布密钥。若后续上游更换签名配置，重新触发构建即可自动跟随。

---

## 📲 公测与交流

- **🍏 Apple TestFlight 公测**：[加入 TestFlight 公测 (iOS / iPadOS / tvOS)](https://testflight.apple.com/join/rkvvdp7J)
- **💬 Telegram 官方群组**：[https://t.me/tanghulutvos](https://t.me/tanghulutvos) (`@tanghulutvos`)

---

## 界面预览

### 🖥️ 桌面端 (Windows / macOS)

| 桌面端宽屏分栏全景 | 桌面端高清播放与选集 |
| :---: | :---: |
| <img src="assets/screenshots/desktop_overview.png" width="440" alt="桌面端全景" /> | <img src="assets/screenshots/desktop_player.png" width="440" alt="桌面端播放器" /> |

### 📱 移动端 (iOS / Android)

| 首页发现与分类 | 搜索与关键词联想 | 热播短剧排行榜 |
| :---: | :---: | :---: |
| <img src="assets/screenshots/mobile_home.png" width="180" alt="首页发现" /> | <img src="assets/screenshots/mobile_search.png" width="180" alt="搜索联想" /> | <img src="assets/screenshots/mobile_rankings.png" width="180" alt="短剧榜单" /> |

| 剧集详情与选集 | 竖屏沉浸式播放 | 横屏全屏影院模式 |
| :---: | :---: | :---: |
| <img src="assets/screenshots/mobile_detail.png" width="180" alt="剧集详情" /> | <img src="assets/screenshots/mobile_player_portrait.png" width="180" alt="竖屏播放" /> | <img src="assets/screenshots/mobile_player_fullscreen.png" width="260" alt="横屏播放" /> |

### 🔴 鸿蒙原生端 (HarmonyOS NEXT)

| 鸿蒙端首页与流式分页 | 鸿蒙端短剧选集与沉浸播放 |
| :---: | :---: |
| <img src="assets/screenshots/harmonyos_home.png" width="220" alt="鸿蒙端首页" /> | <img src="assets/screenshots/harmonyos_player.png" width="220" alt="鸿蒙端播放器" /> |

### 📺 客厅大屏端 (Apple tvOS)

| tvOS 首页瀑布流 | tvOS 剧集详情与选集 |
| :---: | :---: |
| <img src="assets/screenshots/tvos_home.png" width="380" alt="tvOS首页" /> | <img src="assets/screenshots/tvos_detail.png" width="380" alt="tvOS详情" /> |

| tvOS 热播排行榜 | tvOS 全屏播放与控制层 |
| :---: | :---: |
| <img src="assets/screenshots/tvos_rankings.png" width="380" alt="tvOS榜单" /> | <img src="assets/screenshots/tvos_player.png" width="380" alt="tvOS播放器" /> |

---

## 平台支持矩阵

| 平台 | 架构与特性 | 交付产物 |
| :--- | :--- | :--- |
| **Android / Android TV** | 适配手机、折叠屏与电视大屏，支持竖屏滑动手势、画中画（PiP）浮窗与遥控器焦点导航 | 原生 Flutter + NDK，输出 APK / AAB |
| **iOS / iPadOS** | 原生画中画（PiP）、后台续播、深色模式自适应、双屏折叠设备适配与 iCloud 进度同步 | 支持 TestFlight 一键安装 / IPA |
| **HarmonyOS NEXT** | 华为纯血鸿蒙原生工程（`harmonyos/`），纯 ArkTS + ArkUI 架构，集成 OpenSSL CENC 硬件级流式解密与 AVPlayer 硬解 | 签名 HAP 安装包 |
| **Apple tvOS** | 独立原生大屏工程（`tvos/`），SwiftUI + Siri Remote 焦点引擎 + AVKit 原生渲染 | 独立 Xcode 工程，输出 tvOS IPA |
| **Windows / macOS** | 桌面端大屏自适应分栏视窗，支持 libmpv 硬件解码与键盘方向键快捷操作 | 免安装绿色便携包 / PKG |

---

## 核心功能

- 📺 **全端硬件级解码**：iOS / tvOS / HarmonyOS 原生支持加密短剧边下边解流式播放，多清晰度自适应切换、实时弹幕与连播预加载。
- 📱 **多端手势与画中画**：手机竖屏上下滑换集、长按 3 倍速快进；横屏手势精准调节音量/亮度/进度；支持 iOS 与 Android 系统级画中画（PiP）小窗后台接续。
- 🔍 **分类检索与无限分页**：真人剧、漫剧、AI短剧多分类无缝切换；触底流式无限分页；支持实时联想搜索与本地历史管理。
- 🎬 **剧集详情与多季聚合**：官方系列多季短剧智能聚合展示与快速选集，正序/倒序轻松切换。
- 🗂️ **本地追剧与断点续播**：纯端侧保存追剧收藏，秒级断点续播，支持最近观看记录管理。
- 🔒 **隐私保护与专属空间**：内置九宫格图形手势锁屏、后台多任务防窥虚化及独立私密短剧库。

---

## 构建说明

### Flutter 客户端 (Android / iOS / Windows / macOS)

```bash
# 获取依赖与启动运行
fvm flutter pub get
fvm flutter run

# 构建 Windows x64 发布包 (产物位于 build/windows/x64/runner/Release/)
fvm flutter build windows --release
```

### 鸿蒙原生端 (HarmonyOS NEXT)

```bash
cd harmonyos

# 执行构建并输出签名 HAP (产物位于 entry/build/default/outputs/default/entry-default-signed.hap)
hvigorw --mode module -p module=entry@default -p product=default assembleHap
```

### Apple tvOS 原生端

```bash
cd tvos

# 打开 Xcode 编译或使用 fastlane 打包
open THLRedLook.xcodeproj
```

---

## 📈 Star 历史趋势

<a href="https://star-history.com/#never88gone/THLRedGuo&Date">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=never88gone/THLRedGuo&type=Date&theme=dark" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/svg?repos=never88gone/THLRedGuo&type=Date" />
   <img alt="Star History Chart" src="https://api.star-history.com/svg?repos=never88gone/THLRedGuo&type=Date" />
 </picture>
</a>
