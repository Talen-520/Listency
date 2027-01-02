<p align="center">
  <img src="assets/Listency.png" alt="Listency" width="520" />
</p>

<h1 align="center">Listency</h1>

<p align="center">
面向小商家的本地优先桌面应用，用来运行 AI 电话助手。
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="readme_cn.md">简体中文</a> · <a href="readme_ja.md">日本語</a>
</p>

<p align="center">
  <a href="https://github.com/Talen-520/Listency/actions/workflows/windows-packaged-smoke.yml">
    <img alt="Windows packaged smoke" src="https://github.com/Talen-520/Listency/actions/workflows/windows-packaged-smoke.yml/badge.svg" />
  </a>
  <a href="https://github.com/Talen-520/Listency/actions/workflows/macos-packaged-smoke.yml">
    <img alt="macOS packaged smoke" src="https://github.com/Talen-520/Listency/actions/workflows/macos-packaged-smoke.yml/badge.svg" />
  </a>
  <a href="https://github.com/Talen-520/Listency/actions/workflows/release-draft.yml">
    <img alt="Release draft" src="https://github.com/Talen-520/Listency/actions/workflows/release-draft.yml/badge.svg" />
  </a>
  <a href="https://github.com/Talen-520/Listency/releases">
    <img alt="Releases" src="https://img.shields.io/github/v/release/Talen-520/Listency?include_prereleases&label=release" />
  </a>
  <a href="https://github.com/Talen-520/Listency/actions/workflows/coverage.yml">
    <img alt="Coverage" src="https://github.com/Talen-520/Listency/actions/workflows/coverage.yml/badge.svg" />
  </a>
  <img alt="Python" src="https://img.shields.io/badge/python-%3E%3D3.11-blue" />
  <img alt="Last commit" src="https://img.shields.io/github/last-commit/Talen-520/Listency?label=last%20commit" />
</p>

## 界面预览

<details open>
  <summary><strong>深色主题</strong></summary>
  <br />
  <a href="assets/dark.png">
    <img src="assets/dark.png" alt="Listency 深色主题仪表盘" width="100%" />
  </a>
</details>

<details>
  <summary><strong>浅色主题</strong></summary>
  <br />
  <a href="assets/light.png">
    <img src="assets/light.png" alt="Listency 浅色主题仪表盘" width="100%" />
  </a>
</details>

## Listency 是什么？

Listency 让小商家用 Mac 或 Windows 电脑接听客户来电。填好营业时间、服务内容和预约规则后，AI 助手就能回答常见问题、转接人工，或把需要跟进的事项加入待办。**收到预约请求不代表预约已确认，最终由商家决定。**

无需自行部署服务器。你需要联网并提供 OpenAI 或 Gemini API key。接听真实来电还需要支持语音的 Twilio 号码。接听期间请保持电脑唤醒、应用打开，并让运行服务和电话连接保持开启。尚未接入号码时，可以先用麦克风测试。

## 核心功能

**已发布的 [v0.5.1](https://github.com/Talen-520/Listency/releases/tag/v0.5.1)**

- 选择音色、切换已保存的智能体。对话支持的语言取决于所选模型。
- 设置营业时间、节假日停业和非营业时段的处理规则，提供候选时段并收集缺失的预约信息。
- 在「待办」中跟进回拨、预约请求和转接失败的来电，在日志里查看转写、通话结果和工具调用记录。
- 查看本地统计，运行示例流程检查，导出诊断信息。

**开发分支 `main` 新增，v0.5.1 尚未包含**

- 首次通话引导、五种智能体模板、麦克风波形，以及可调整的通话上限（1 至 60 分钟，默认 5 分钟）。
- 仪表盘显示今日来电、AI 接听率和跨天待办。接听率统计本机记录的来电中进入 AI 会话的比例，不包含未送达应用的拨号。
- 按员工或部门转接电话，在日历的日视图或周视图确认、改期和取消预约。可选接入 [Google 日历和短信](docs/PHONE_SETUP.md#staff-and-bookings)。
- 对比最近 24 小时、7 天或 30 天与上一等长时段的数据。预约转化率为该时段收到的请求中目前处于确认状态的比例，排除可识别的测试和手动新增预约。
- 可选择运行或重试[流程检查](docs/DEVELOPMENT.md#local-evaluations)，不调用 AI 服务。可分别开启新预约、未接来电和人工跟进提醒。
- 开发版电话服务仅支持 Twilio。[自动恢复](docs/PHONE_SETUP.md#automatic-recovery)会重启异常隧道并更新 Webhook，供后续来电使用。

## 快速开始

1. 从 [GitHub Releases](https://github.com/Talen-520/Listency/releases/latest) 下载对应系统的 **macOS 或 Windows ZIP**，解压后参照[安装与校验指南](docs/ALPHA_TESTING.md)操作。应用未做操作系统级签名。
2. 在「设置」中保存 OpenAI 或 Gemini API key，选择服务、模型和音色。
3. 填写「商家资料」，选择智能体并检查启用的工具。
4. 点击「启动」，通过测试通话检查麦克风和助手的回答。接听真实来电前请先结束测试。
5. 在「设置 → 电话连接」选择 Twilio，填写 Account SID、Auth Token 和号码，点击「连接电话」。这会更改该号码的来电路由。等待就绪后拨打该号码，并检查通话日志。

开发版请在「设置 → AI 服务」和「设置 → 电话连接」分别保存配置。详见[电话配置指南](docs/PHONE_SETUP.md)。

## 自动更新

自 v0.5.0 起，打包版在启动后及运行期间每 12 小时检查更新。可在「设置 → 应用更新」手动检查（开发版位于「通用」），选择「立即更新」或「稍后」。测试通话或客户通话期间无法安装。更早的版本需要先手动安装一次当前正式版。

更新器会验证最新正式版更新包的签名，不推送草稿或预发布版。更新包签名与操作系统签名相互独立。本地数据保存在应用目录之外，升级前建议[备份数据](docs/DEVELOPMENT.md#upgrade-from-v051)。

## 工作方式

<p align="center">
  <a href="assets/how-it-works.svg">
    <img src="assets/how-it-works.svg" alt="Listency 架构流程图" width="100%" />
  </a>
</p>

## 本地数据与隐私

- 凭证保存在本地 `.env`，商家资料、转写、待办和日志保存在 SQLite。请妥善保管这些文件及备份。
- 本地优先不等于离线。所选 AI 服务会接收音频、指令和相关工具结果。首次生成未缓存的音色预览也会请求该服务。
- 自动电话连接通过 cloudflared 将 Twilio 回调和通话音频送达本地后端。应用未收到来电事件时无法发出未接来电提醒。
- 开发版可能向 AI 发送员工姓名和部门。Google 日历服务账号密钥以明文保存在 SQLite。启用前请阅读[日历与短信说明](docs/PHONE_SETUP.md#owner-approved-bookings)。

## 本地开发

准备好 Python 3.11+、Node.js 和 pnpm 后，在仓库根目录运行：

```bash
pnpm run dev:web
```

打开 Vite 输出的地址（通常为 `http://127.0.0.1:5173/`）。此命令启动 Python 后端和浏览器界面，无需编译 Rust。验证 Tauri 桌面应用时使用 `pnpm dev`。

- [开发与测试](docs/DEVELOPMENT.md)
- [架构与数据流](docs/DEVELOPMENT.md#architecture)
- [发布流程](docs/RELEASE.md)

请保持改动范围明确，同步更新相关文档，不要提交密钥或客户数据。

## 许可证

[Apache License 2.0](LICENSE)。
