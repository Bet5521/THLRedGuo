# iOS 26 未越狱设备安装指南（THLRedGuo / 糖葫芦 IPA）

> 适用场景：iPhone/iPad 运行 iOS/iPadOS 26，未越狱，无法使用 TrollStore。
> 产物来源：GitHub Release **win-ios-4-1**
> https://github.com/Bet5521/THLRedGuo/releases/tag/win-ios-4-1 （对应 Actions 运行 https://github.com/Bet5521/THLRedGuo/actions/runs/50617524931 ）
>
> **本次构建实际情况**：两个平台均构建成功，但仓库未配置 Apple 分发证书/App Store Connect API 密钥，
> 因此 iOS 产物是未签名包（`*-ios-unsigned.ipa` + `*-ios-unsigned-app.zip`），**必须按方案 B/C 自签后才能装到未越狱的 iOS 26 设备**。方案 A 只在配置了证书后适用。
> Windows 用户可从同一个 Release 下载 `*-windows-x64.zip`（89.1 MB），解压即用。

## 0. 先拿到 IPA

1. 打开 Release 页：https://github.com/Bet5521/THLRedGuo/releases/tag/win-ios-4-1
2. 在 **Assets** 中下载 `THLRedLook-*-ios-unsigned.ipa`（约 30 MB）；校验文件 `SHA256SUMS.txt` 可核对完整性。
3. 按文件名区分：
   - `*-ios.ipa`：已用 Apple 分发证书签名，可走 TestFlight（方案 A）。
   - `*-ios-unsigned.ipa`：未签名包，必须走方案 B/C 自签。
   - `*-ios-unsigned-app.zip`：未签名 `.app`，供工具直接使用，普通用户可忽略。

## 方案 A：TestFlight 安装（推荐，前提是有 Apple 开发者凭证）

适用：构建日志里「配置 iOS 发布签名环境」显示证书已配置，且「上传 iOS 至 App Store Connect」成功。

1. App Store 搜索并安装 **TestFlight**。
2. 在 App Store Connect → TestFlight → 对应 App → 测试组，把你的 Apple ID 加为内部/外部测试者；
   若工作流已发布公开组，直接使用公开链接。
3. 打开 TestFlight → 接受邀请/打开公开链接 → 点击 **安装**。
4. 首次打开若提示「不受信任的企业开发者」：
   设置 → 通用 → VPN 与设备管理 → 选择开发者描述文件 → **信任**。

优点：7 天不过期（TestFlight 版本通常 90 天），无电脑依赖，最稳。

## 方案 B：Sidestore 自签安装（免费 Apple ID，无需付费开发者）

适用：只有 `*-ios-unsigned.ipa`，且没有付费开发者账号。iOS 26 未越狱设备的可行路径。

准备：
- 一台电脑（Windows 需装 iTunes 或 Apple Mobile Device Support + iCloud；macOS 直接可用）
- 一个 Apple ID（建议注册专用小号，不要用主号）
- 数据线

步骤：
1. 电脑安装 Sidestore（https://sidestore.io/），按向导用 Apple ID 登录。
2. iPhone：设置 → 隐私与安全性 → 打开 **开发者模式**（iOS 16+ 必需，重启确认）。
3. 数据线连接电脑，手机点「信任此电脑」，输入锁屏密码。
4. Sidestore 点左上角 **+** → 选择解压出的 `*-ios-unsigned.ipa` → 安装。
5. 手机：设置 → 通用 → VPN 与设备管理 → 选中你的 Apple ID 描述文件 → **信任**。
6. 回到主屏幕即可打开 App。

**7 天续签**：免费 Apple ID 签名有效期 7 天。Sidestore 需在过期前用同一电脑重新签名；
若开了自动刷新（需要配对设备），按提示安装固件并在同一 Wi-Fi 下刷新。

## 方案 C：AltStore 自签（方案 B 的备选）

1. 电脑安装 AltServer（https://altstore.io/），Windows 同样需要 iTunes。
2. 用 Apple ID 登录 AltStore，数据线连接手机后安装 AltStore 到手机。
3. 手机设置 → 通用 → VPN 与设备管理 → 信任描述文件。
4. 在 AltStore 的「My Apps」点 **+** → 选择 `*-ios-unsigned.ipa` 安装。
5. 同样需要每 7 天用 AltServer 刷新（Wi-Fi 需同一网络，或 USB 直连更稳）。

## 常见失败与处理

| 现象 | 原因 | 处理 |
|---|---|---|
| 安装后打开立即闪退 | 未信任描述文件 | 设置 → 通用 → VPN 与设备管理 → 信任 |
| 提示「App 需要开发者模式」 | iOS 16+ 强制 | 设置 → 隐私与安全性 → 开发者模式 |
| 7 天后打不开 | 免费签名过期 | Sidestore/AltStore 重新签名 |
| 侧载时报错「无法验证 App」 | Apple ID 非专用/被风控 | 换一个专用 Apple ID |
| TestFlight 显示版本过期 | 构建超过 90 天 | 重新跑 Actions 生成新构建 |
| 想用 TrollStore | iOS 26 未越狱不支持 | 放弃，改用方案 B/C |

## 风险提示

- 个人 Apple ID 自签：**每 7 天必须重签**，且同时最多 3 个自签 App；Apple 可能封禁用于频繁侧载的账号，建议用专用小号。
- 签名过程需要电脑和 Apple ID 密码（ Sidestore/AltStore 会生成应用专用密码，不要在第三方网站输入主账号密码）。
- 未签名 IPA 不可直接安装到未越狱 iOS 26 设备，必须通过上述任一方式签名。
- 该 IPA 是第三方修改版，安装前请自行评估账号与隐私风险；不要在自签版本登录重要账号。
