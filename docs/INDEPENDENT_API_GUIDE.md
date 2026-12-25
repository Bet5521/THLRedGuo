# 独立接口托管与导入指南（免重装 APP 更新数据源）

> 适用对象：希望**只更新数据源接口、不重新发 APP 包**的使用者 / 二次开发者。
> 前提：APP 已具备「设置 → JS 数据源插件管理 → 网络订阅导入」入口（Android / iOS / iPadOS / Windows / macOS / tvOS）。
> 重要：本方案**不提供音视频资源**，也不绕过上游的免责声明；只说明如何把「接口规则脚本」外置托管。

---

## 一、工作原理（一句话）

接口逻辑在端侧 `.js` 脚本里，APP 只负责执行脚本；把脚本放到一个稳定的 HTTPS 地址，用 APP 的「网络订阅导入」拉取即可。**脚本更新 ≠ APP 更新**。

```
[你的 HTTPS 静态站点]
   ├── sources/hongguo.js      ← 接口实现（脚本本体）
   └── manifest.json           ← 版本 / 哈希 / 变更日志（可选但推荐）
                 │
                 │  APP「网络订阅导入」输入 https://.../sources/hongguo.js
                 ▼
[设备端数据源目录] → 激活源 → home/category/search/detail/play 全部走新脚本
```

---

## 二、托管硬性要求

来自 `SOURCE_DEVELOPMENT.md` 与 `lib/core/js/js_source_service.dart`：

| 项 | 要求 |
| :--- | :--- |
| 协议 | `https://` 强烈推荐（tvOS 需可达；Flutter 仅允许 http/https，且 URL 不得含用户名密码） |
| URL 路径 | **必须以 `.js` 结尾**；tvOS 直接取路径最后一段作为文件名 |
| 文件名 | 建议 `<meta.id>.js`，例如官方源必须叫 `hongguo.js`（tvOS 依赖「文件名去掉 `.js` == `meta.id`」自动激活） |
| 文件体积 | Flutter ≤ 4 MB；tvOS 单次 spider 调用总预算 15s |
| 编码 | UTF-8 |
| 响应 | HTTP 200–299，15 秒内返回 |
| 元数据 | `meta` 必须是文件最前面的字面量对象，含 `id` / `name` / `version`，建议 `features` 写在同一行 |
| 顶层代码 | 不要发起网络请求、不要依赖宿主对象（tvOS 会在无 `fetch` 的空环境执行整个脚本读取 meta） |

---

## 三、接口契约速查

外部插件可完整实现五个核心接口（返回结构详见上游 `SOURCE_DEVELOPMENT.md` 第三节）：

```javascript
const meta = {
  id: "my_source",            // 唯一标识，勿用 "hongguo"（官方源保留）
  name: "示例短剧源",
  version: "1.0.0",           // 语义化版本；更新时必须递增
  features: ["search", "categories"]
};

async function home(filter) { return { class: [{ type_id: "all", type_name: "全部" }], filters: {} }; }
async function category(tid, pg, filter, extend) { return { page: pg, pagecount: pg, hasMore: false, limit: 20, total: 0, list: [] }; }
async function search(wd, quick, pg) { return { page: pg, pagecount: pg, hasMore: false, limit: 20, total: 0, list: [] }; }
async function detail(id) { return { list: [] }; }
async function play(flag, id, flags) { return { parse: 0, url: "", header: {}, error: "NO_STREAM" }; }

var spider = { meta, home, category, search, detail, play };
if (typeof module !== "undefined" && module.exports) module.exports = spider;
```

剧目卡片字段：`vod_id`、`vod_name`、`vod_pic`、`vod_remarks`、`vod_episodes`、`vod_content`、`vod_tag` 等。
分集串：`vod_play_url` 用 `#` 分隔「标题$标识」，多线路用 `$$$` 分隔（只读第一条）。
播放标识建议带 `_` 或 `/`，或直接是 `http(s)://` 直链，避免 Flutter 自动拼接前缀导致双端不一致。

---

## 四、版本与覆盖规则（最容易踩坑）

### 4.1 官方源 `hongguo` 的特殊规则

APP 启动时用包内 `assets/sources/hongguo.js` 覆盖本地同名源，**除非**本地已导入版本的 `meta.version` 更高。

- 当前内置版本：`1.1.0-dev.23`（随上游更新变化，可从 `assets/sources/hongguo.js` 顶部读取）。
- 因此远程托管 `hongguo.js` 时，**每次更新必须递增 `meta.version`**，否则重启后会被内置源还原。
- 版本号比较采用 `JsSourceMeta.isVersionNewer`，建议使用 `x.y.z` 或 `x.y.z-dev.N` 形式，保持单调递增。

### 4.2 外部源（非 `hongguo` id）

- 不会被内置源覆盖，只要不手动删除即可长期生效。
- 但账号、弹幕、榜单、推荐流等能力不可用（见分析文档第三节）。
- 若使用官方源 id 但修改了字节，**账号能力会因 SHA-256 不一致而失效**——这是设计上的信任边界，不要试图绕过。

### 4.3 各端差异

| 端 | 导入方式 | 自动激活 | 备注 |
| :--- | :--- | :---: | :--- |
| Android / Windows | 本地文件 / URL / 粘贴源码 | 否，需手动启用 | QuickJS，单次响应 ≤ 2 MB |
| iOS / iPadOS / macOS | 本地文件 / URL / 粘贴源码 | 否，需手动启用 | JavaScriptCore，行为同上 |
| Apple tvOS | 仅 URL | **是**（文件名 == meta.id 时） | 15s 总预算，fetch 串行 |
| HarmonyOS NEXT | 暂不支持 | — | 只能运行内置官方源 |

---

## 五、清单文件（manifest.json）

清单不是 APP 强制要求的，但强烈建议随脚本一起发布：它是**唯一能告诉使用者「当前版本、哈希、变更内容」的机器可读来源**，也便于自动化更新助手校验。

Schema：`docs/source_manifest.schema.json`，样例：`docs/examples/source_manifest.example.json`。

最小字段：

```json
{
  "schemaVersion": 1,
  "id": "hongguo",
  "name": "官方免费短剧（远程接口）",
  "version": "1.1.0-dev.24",
  "url": "https://example.com/thl/sources/hongguo.js",
  "sha256": "<64 位十六进制>",
  "updatedAt": "2026-12-06T00:00:00Z",
  "minAppVersion": "1.0.0",
  "features": ["search", "categories"],
  "changelog": ["修复追剧列表标题回退链", "更新播放签名参数"]
}
```

字段说明：

| 字段 | 必填 | 说明 |
| :--- | :---: | :--- |
| `schemaVersion` | ✅ | 固定 1 |
| `id` | ✅ | 与脚本 `meta.id` 一致 |
| `name` | ✅ | 展示名 |
| `version` | ✅ | 与脚本 `meta.version` 一致；高于内置版本才不会被覆盖 |
| `url` | ✅ | 脚本直链，必须以 `.js` 结尾 |
| `sha256` | ✅ | 脚本文件字节的 SHA-256，用于完整性校验 |
| `updatedAt` | ✅ | ISO 8601 时间 |
| `minAppVersion` | 否 | 需要的最低 APP 版本 |
| `features` | 否 | 与脚本 meta.features 对齐 |
| `changelog` | 否 | 本次变更说明 |

---

## 六、校验工具用法

`tools/verify_source_manifest.py` 只依赖 Python 标准库：

```bash
# 在线校验：拉取清单中的 url，逐项核对
python tools/verify_source_manifest.py --manifest manifest.json --fetch

# 离线校验：用本地脚本文件核对哈希与 meta
python tools/verify_source_manifest.py --manifest manifest.json --script ./hongguo.js

# 只生成清单骨架（哈希留空，后续填）
python tools/verify_source_manifest.py --init --id hongguo --url https://example.com/hongguo.js --out manifest.json

# 运行单元测试
python -m unittest tools/test_verify_source_manifest.py -v
```

退出码：`0` 全部通过，`1` 存在失败项。输出为结构化文本，便于 CI 调用。

校验项：

1. JSON 可解析、必填字段齐全、类型正确；
2. `url` 为 http(s)、路径以 `.js` 结尾、无 userinfo；
3. `version` 符合语义化版本（允许 `-dev.N` 后缀）；
4. 脚本 UTF-8 可解码、≤ 4 MB；
5. 脚本字节 SHA-256 与清单一致；
6. 脚本第一个 `id:` / `name:` / `version:` 字面量与清单一致（模拟 Flutter 正则提取）；
7. URL 末段文件名 == `<meta.id>.js`（tvOS 自动激活规则）。

---

## 七、标准更新流程（免发版）

1. 修改接口脚本，递增 `meta.version`；
2. 计算 `sha256`，更新 `manifest.json` 的 `version` / `sha256` / `updatedAt` / `changelog`；
3. 运行 `verify_source_manifest.py --fetch`，全部通过；
4. 上传两个文件到同一 HTTPS 目录（注意缓存：脚本 URL 建议带版本号，如 `/sources/hongguo-1.1.0-dev.24.js`，避免 CDN 缓存旧文件；此时文件名规则要求 meta.id 与文件名一致，tvOS 端需保持 `hongguo.js` 作为最终文件名或用重定向）；
5. 用户在 APP 内「设置 → JS 数据源插件管理 → 网络订阅导入」输入清单里的 `url`，导入并启用；
6. iOS / iPadOS / Android 需手动确认激活；tvOS 导入后自动激活。

> 提醒：步骤 5 仍需用户操作一次。若要做到「APP 自动检查更新」，见分析文档方案 C——它要求改客户端信任模型，当前 fork 未实施。

---

## 八、风险与边界

- **不要从不可信来源导入脚本**：脚本运行在与 APP 相同的网络环境，可读取接口请求；官方源的账号能力虽受 SHA-256 保护，但普通接口请求不受该保护。
- **签名占位符**：上游官方源需要 CI 注入签名配置（`__THL_HONGGUO_SIGNING_ID_BASE64__` 等）。自行托管官方源时若占位符未替换，播放取流会失败；这不是清单工具能解决的问题。
- **合规**：本项目仅供编程技术交流与架构研究，禁止商业牟利或侵权用途；托管接口清单亦应遵守同一约束。
