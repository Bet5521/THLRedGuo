# 糖葫芦Haw 平台支持与「独立接口化」可行性分析

> 分析对象：`never88gone/THLRedGuo`（main 分支，2026-12-06 快照）
> 分析依据：README、SOURCE_DEVELOPMENT.md、22 条 Issue（含作者回复）、`lib/` / `assets/sources/` / `.github/ci/` 源码、平台工程配置。
> 本文件是 **fork 新增的分析文档**，不改变上游项目定位，也不提供任何音视频资源。

---

## 一、结论速览

| 问题 | 结论 | 置信度 | 关键证据 |
| :--- | :--- | :---: | :--- |
| 能否在 **iPad** 上使用？ | **可以**。iOS/iPadOS 是正式的 Flutter 交付目标，TestFlight 明确标注 iOS/iPadOS/tvOS；Info.plist 为 iPad 单独声明了四向旋转；支持原生画中画、后台续播、iCloud 进度同步、AirPlay 投屏。 | 高 | README 平台矩阵/公测章节、`ios/Runner/Info.plist`、`SOURCE_DEVELOPMENT.md`、Issue #17 |
| 能否在 **安卓手机** 上使用？ | **可以**。Flutter + NDK 输出 APK/AAB，覆盖手机/折叠屏/Android TV；多名用户在 Android 17 真机上反馈与提 Issue，说明有真实可用安装包的迭代链路。 | 高 | README 平台矩阵、Issue #8/#10/#12/#13、`android/app/build.gradle.kts` |
| 能否改造为**独立接口**、避免频繁更新 APP？ | **部分可以，且已经具备底座**。核心浏览/搜索/详情/播放五大接口本就运行在端侧 JS 数据源插件中，可通过 HTTP(S) URL 远程导入；但官方源的账号、弹幕、榜单、推荐流等功能被 SHA-256 强绑定到安装包内置脚本，**无法靠换 JS 文件保留**。 | 高 | `SOURCE_DEVELOPMENT.md` 第 1/3/5 节、`lib/core/js/js_source_service.dart`、`lib/core/js/catpaw_js_runtime.dart`、Issue #11/#20 |
| 是否值得做？ | **值得，但要分层**：把「接口定义 + 数据源脚本 + 版本清单」外置为独立可托管单元（P0），可以做到源变更不发版；若要连账号/弹幕也热更新，需要改客户端信任模型（P1，有安全风险，需另行评估）。 | 中 | 见第四节方案对比 |

---

## 二、平台支持证据详述

### 2.1 iPad / iPadOS

| 维度 | 结论 | 证据 |
| :--- | :--- | :--- |
| 构建产物 | Flutter iOS target，TestFlight 一键安装 / IPA | README「平台支持矩阵」「公测与交流」 |
| iPad 专属配置 | `UISupportedInterfaceOrientations~ipad` 含 Portrait / PortraitUpsideDown / LandscapeLeft / LandscapeRight | `ios/Runner/Info.plist:104-110` |
| 折叠/双屏 | README 明确「双屏折叠设备适配」；仓库含 `iphone_duo_home.png`、`iphone_duo_unfolded.png` 截图 | README、assets/screenshots |
| 播放能力 | 原生 PiP、后台续播、加密流边下边解、AirPlay 纯视频投屏 | README 核心功能、Issue #17 作者回复 |
| 数据同步 | iCloud 进度同步 | README 平台矩阵 |
| JS 数据源 | iOS/macOS 使用 Apple JavaScriptCore，支持本地文件、URL、粘贴源码三种导入方式，与 Android/Windows 行为一致 | SOURCE_DEVELOPMENT.md 第 1 节 |

> 注意：iPad 运行的是同一份 iOS 构建（Universal），不是独立 iPad App；UI 由 Flutter 按屏幕尺寸自适应。因此 iPad 上不存在「另发一个包」的问题，但任何 Flutter 层改动仍需重新发 iOS 版本。

### 2.2 Android 手机 / Android TV

| 维度 | 结论 | 证据 |
| :--- | :--- | :--- |
| 构建产物 | Flutter + NDK，APK / AAB；`minSdk = flutter.minSdkVersion`，Issue #2「Android 7.1 / N1 盒子装不上」作者已回复修复 | README、`android/app/build.gradle.kts:79`、Issue #2 |
| 真机覆盖 | Android 17（OnePlus PYB110）、Android 8（TOSHIBA MStar m7221）、Android TV 遥控器焦点链路 | Issue #8/#10/#12/#13/#16 |
| 手势与播放器 | 竖屏上下滑切集、横屏音量/亮度/进度手势、画中画、硬解优先/软解兜底 | README 核心功能、Issue #8 |
| 已知短板 | 老款 Android TV（MStar / Android 8）在加密 HEVC + 硬解优先下仍有百毫秒级呈现间隔；部分机型弹幕/合成开销偏高 | Issue #8、#3、#16 |
| 其他已修复问题 | 鼠标拖动横向列表失效（Flutter `dragDevices` 默认不含鼠标）、浅色模式「我的」页白底白字、追剧列表标题/封面回退链缺失 | Issue #12/#13/#10 |

> 结论：Android **手机**可用性良好；Android **TV** 可用但对老硬件需要额外调优。若目标仅为手机，当前包即可满足。

---

## 三、「独立接口」现状：架构已经具备什么

本项目**没有中转服务器**，全部网络请求与规则解析在设备端 JS 沙箱完成。这一点天然适合「接口独立化」——接口逻辑本来就与原生代码解耦。

### 3.1 现有接口协议（CatPawOpen / CatVodOpen Spider v1.0.4）

| 接口 | 作用 | 外部插件可用 |
| :--- | :--- | :---: |
| `meta` | 源标识、名称、版本、能力声明 | ✅ |
| `home(filter)` | 首页分类 | ✅ |
| `category(tid, pg, filter, extend)` | 分类分页 | ✅ |
| `search(wd, quick, pg)` | 搜索 | ✅ |
| `detail(id)` | 详情与分集 | ✅ |
| `play(flag, id, flags)` | 播放直链与请求头 | ✅ |
| `accountRequest` / `accountParse` | 登录、追剧、历史、社交 | ❌ 强绑定官方内置源 |
| `danmaku` / `rankingBoards` / `rankings` / `suggestions` / `feed` / `seriesSeasons` / `recommendations` | 弹幕与各类推荐 | ❌ Flutter 固定路由到内置官方源 |

### 3.2 已经实现的远程导入能力

`lib/core/js/js_source_service.dart` 的 `importFromUrl()` 已支持：

- 协议白名单：`http` / `https`，禁止 `userInfo`；
- 连接与读取超时：15 秒；
- 单文件上限：4 MB，UTF-8；
- URL 末段作为文件名（tvOS 要求文件名 = `meta.id + .js`）；
- 导入后写入设备端数据源目录并可选择激活。

因此：**换一个 URL 上的 `.js` 文件，就能改变客户端的接口行为，无需重装 APP**。这就是用户所问「独立接口信息」的现有基础。

### 3.3 版本覆盖规则（决定远程源能否长期生效）

`JsSourceService.initialize()` 启动时遍历 `kPresetJsSources`，逻辑为：

```dart
if (_sources.any((source) =>
    source.id == preset.id &&
    JsSourceMeta.isVersionNewer(source.version,
        JsSourceMeta.scriptVersion(script)))) {
  continue; // 已导入的版本比内置源更新 → 保留
}
// 否则用 assets/sources/hongguo.js 覆盖
```

含义：

- 远程导入的 `hongguo.js` **只要 `meta.version` 高于内置版本**（当前内置为 `1.1.0-dev.23`），重启后不会被内置源覆盖；
- 同版本或更低版本会被内置源还原；
- 同一 `meta.id` 重复导入直接覆盖，不比较版本（导入当下生效，但重启受上面规则约束）。

### 3.4 硬边界：为什么「完全不装新版」做不到

| 限制 | 具体表现 | 影响 |
| :--- | :--- | :--- |
| **账号能力 SHA-256 锁定** | Flutter 调用 `accountRequest` / `accountParse` 前要求 `meta.id === "hongguo"` 且脚本字节 SHA-256 与包内 `assets/sources/hongguo.js` **完全一致**；tvOS 直接固定读 `BuiltInHongguoJSContent` | 远程更新后的官方源会失去登录、追剧/历史同步、点赞关注 |
| **签名配置需 CI 注入** | `hongguo.js` 内含 `__THL_HONGGUO_SIGNING_ID_BASE64__` / `__THL_HONGGUO_SIGNING_MATERIAL_BASE64__` 两个占位符，由 `.github/ci/configure_signing.py` 从 Secret `HONGGUO_SIGNING_CONFIG` 注入（Issue #11） | 第三方无法自行生成可用的完整官方源，自建 iOS 包也拿不到这两项 |
| **平台能力差异** | HarmonyOS NEXT 暂未开放外部源导入；tvOS 仅支持 URL 导入且单次调用 15s 预算 | 鸿蒙端无法靠远程源热更新；tvOS 更新源更脆弱 |
| **无订阅式自动更新** | 设置页支持「网络订阅导入」，但需用户手动触发；Issue #20 明确批量导入/订阅清单未支持 | 源变更后用户仍需手动重新导入一次 |
| **无完整性校验** | `importFromUrl()` 只校验大小/编码，不校验签名或清单哈希 | 远程源被篡改的风险由用户自行承担 |

---

## 四、三种改造方案对比

| 方案 | 做法 | 能否避免发版 | 改动量 | 风险 | 建议 |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **A. 外置接口清单 + 远程 JS 源（零客户端改动）** | 将接口契约、脚本 URL、版本、SHA-256、变更日志写成独立 `manifest.json`，托管在 HTTPS 静态站点；用户/脚本在客户端「网络订阅导入」中填该 URL | ✅ 核心五接口可热更新 | 无（fork 内新增文档与工具） | 账号/弹幕/榜单不可用；需手动导入 | **P0，本次已落地** |
| **B. A + 本地更新助手** | 增加 `tools/verify_source_manifest.py`，校验清单/哈希/元数据/版本，生成可直接复制的导入链接 | ✅ 同上 | 低（Python 脚本 + 单测） | 依赖用户运行一次脚本 | **P0，本次已落地** |
| **C. 客户端自动拉清单 + 信任模型改造** | 启动时按订阅地址拉取 manifest，校验签名后自动导入；把「字节完全一致」改为「公钥签名验证 + 来源白名单」 | ✅ 全功能热更新 | 高（Flutter + tvOS + 鸿蒙三端） | **安全风险高**：放宽信任等于允许第三方脚本拿到账号 Cookie 注入通道；需重新设计密钥轮换与降级策略 | **P1，仅出方案不实施** |

> 明确建议：**不要直接把 SHA-256 全等校验改成「跳过校验」**。该校验是账号 Cookie 注入的信任根，绕过它等于把登录凭据暴露给任意远程脚本。若必须做 C，应采用「发布方私钥签名 + 客户端内置公钥」而不是「任意 URL 可导入即用」。

---

## 五、本次 fork 的落地内容

| 文件 | 作用 |
| :--- | :--- |
| `docs/PLATFORM_AND_API_ANALYSIS.md` | 本分析文档 |
| `docs/INDEPENDENT_API_GUIDE.md` | 独立接口托管与导入操作指南（含各端差异、版本规则） |
| `docs/source_manifest.schema.json` | 远程源清单 JSON Schema |
| `docs/examples/source_manifest.example.json` | 可直接改造的清单样例 |
| `tools/verify_source_manifest.py` | 清单校验器：版本/URL/大小/UTF-8/SHA-256/meta/文件名规则 |
| `tools/test_verify_source_manifest.py` | 校验器单元测试（纯标准库，无需 Flutter） |
| `README.md` | 新增「平台支持结论」与「独立接口 / 免发版更新」章节 |

**未改动**：`lib/`、`assets/sources/`、`tvos/`、`harmonyos/` 等上游功能代码。本 fork 保持与上游源码一致，新增内容均为文档与离线工具，避免引入无法在本机验证的 Flutter 改动。

---

## 六、后续建议（按优先级）

- **P0**：用本仓库的清单模板，把实际使用的源脚本托管到自有 HTTPS 路径；每次源变更只更新脚本 + 清单，客户端用「网络订阅导入」重新导入。
- **P1**：若确实需要「账号/弹幕也免发版」，先做威胁建模：设计签名清单、密钥轮换、脚本来源白名单、失败回退到内置源，再分端实施（Flutter → tvOS → 鸿蒙）。
- **P2**：推动上游支持「订阅清单批量导入 / 自动检查更新」（对应 Issue #20），这是让普通用户真正免操作的最优解；也可在 fork 中单独打补丁，但需有 Flutter 构建环境后实施。
