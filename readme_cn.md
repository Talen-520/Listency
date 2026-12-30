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
  <img alt="Tests" src="https://img.shields.io/badge/tests-unittest%20passing-brightgreen" />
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

Listency 帮助小商家在本地桌面应用中运行 AI 电话助手。

店铺、酒店、餐厅、美容院、诊所或服务型商家可以把电话号码连接到 AI 语音助手，让它接听客户来电、回答营业信息、收集预约详情、处理常见请求、在需要时转接人工，并保存通话记录供之后查看。

Listency 面向非技术用户。它提供一个简单的本地控制面板，而不是要求用户搭建云端后端、复杂后台或呼叫中心系统。

Listency 可在 macOS 和 Windows 本地运行。API key、商家信息、转写记录、工具调用和日志都保存在用户自己的电脑上。启用电话功能时，Listency 会创建一个临时安全隧道，让 Twilio 能把来电转发到本地应用。

## 核心功能

- 用于客户来电的 AI 电话助手
- 在自己的电脑上运行语音助手，无需部署服务器，可随时停止
- 连接真实电话号码前，可先用麦克风测试
- 支持多语言语音对话，具体取决于所选 AI provider 和模型
- 本地商家知识库，可保存营业时间、服务、价格、政策、FAQ 和预约规则
- 预约信息收集，支持候选可用时段检查、缺失信息标记和员工最终确认边界
- 遇到需要人工处理的来电时支持转接
- 对话结束后可由 AI 主动挂断
- 跟进事项 Inbox，并可开启桌面提醒，提示需要店主处理的任务
- 保存 transcript、工具调用记录、电话记录和运行日志
- 本地分析，可查看通话结果、跟进请求、工具使用和需要店主关注的问题
- 本地评估中心，可在真实来电测试前检查核心智能体流程
- 可导出诊断信息，帮助排查 provider、电话连接和运行状态问题
- API key、商家资料、日志和转写记录本地优先保存
- 支持 macOS 和 Windows 桌面应用体验
- 支持通过自动安全隧道连接 Twilio 电话号码

**开发版新增（v0.5.1 不包含）：** 首次配置引导、五种助手模板、实时麦克风波形、
可调通话时长、按员工或部门转接，以及商家手动确认、改期和取消预约。可选接入
Google 日历和 Twilio 短信。详见[配置说明](docs/PHONE_SETUP.md#staff-and-bookings)。
开发版中，请在「设置 > AI 服务」保存密钥和模型，在「设置 > 电话连接」单独保存电话配置。
通话时长上限和应用更新位于「通用」。

开发版仪表盘从商家时区的当天零点开始统计来电，未设置时使用电脑时区。
AI 接听率指本机记录的电话中接入 AI 会话的比例，不代表运营商收到的全部拨号或问题解决率。
待确认预约和待回拨包含往日未处理的请求。点击数字可查看对应待办，点击最近的请求可直接查看详情。

开发版的**日历**支持按日、按周查看 Listency 已确认的预约。点击空白时段可新增预约，
也可从**待确认预约**中处理来电请求。拖动预约可改期，拖动下边缘可调整时长，
确认后才会保存。点击已有预约可取消。
连接 Google 日历后，当前日或周视图约每 30 秒刷新一次。外部日程只显示为只读的忙碌时段；
已关联预约会同步 Google 端的改期和明确取消，不会自动发送短信。

开发版的**评估**页面支持运行全部 10 项检查或勾选指定场景。打开历史记录可查看工具调用、
生成的待办，并单独重试失败项。每项检查使用独立的示例数据，不会拨打电话、调用 AI 服务，
也不评判智能体的实际对话质量。

开发版的**分析**可对比最近 24 小时、7 天或 30 天与上一等长时段的数据，
按商家时区查看来电趋势和高峰时段。预约转化率是各时段收到的预约请求中，
当前处于确认状态的占比。已取消的请求仅计入总数，测试和手动新增的预约不计入统计。

开发版可在**设置 → 通知**中分别开启新预约请求、未接来电和人工跟进提醒。
点击应用内提醒可打开对应待办。桌面通知需单独开启，不显示客户信息。
提醒仅在 Listency 运行时生效；如果电话服务商没有将来电事件送达应用，Listency 无法识别该未接来电。

## 快速开始

普通用户：

1. 从 [GitHub Releases](https://github.com/Talen-520/Listency/releases) 下载 Listency 打包版本。
2. 打开桌面应用。
3. 在 Settings 中填写 OpenAI 和/或 Gemini API key，并点击保存。
4. 选择 provider、模型和声音。
5. 填写 Business Info，然后选择或编辑 Agent prompt。你可以为不同通话流程保存多个 agent。
6. 点击右上角 `Start` 启动 Runtime，按钮会切换为 `Stop`。
7. 真实来电必须连接一个电话 provider。第一版正式发布推荐使用 [Twilio](https://www.twilio.com)：在 Settings 中填写 Twilio Account SID、Auth Token 和电话号码，点击 `Connect Phone`，然后拨打配置好的号码测试。

Telnyx 目前仍属于 experimental，不建议在第一版正式发布中用于 production。

### 未签名版本的信任提示

当前公开构建会保持 unsigned。以下命令只应用于从本仓库下载的构建。

如果 macOS 显示 `"Listency" is damaged and can't be opened`，在解压或安装后移除下载隔离标记：

```bash
xattr -dr com.apple.quarantine /path/to/Listency.app
```

如果 Windows 阻止下载的安装包或 portable app，在解压后的 release 文件夹中打开 PowerShell，移除 Mark-of-the-Web 标记：

```powershell
Unblock-File .\Listency_*_x64-setup.exe
Get-ChildItem .\portable -Recurse | Unblock-File
```

这些提示是 unsigned 构建的预期行为。

## 自动更新

从 `v0.5.0` 开始，Listency 打包应用会在启动后不久检查最新的正式
GitHub Release，并在应用持续运行时每 12 小时检查一次。也可以在
`设置 -> 应用更新` 中手动检查。

- 选择“立即更新”会下载、验证、安装并重启应用。
- 选择“稍后”可继续工作，并在准备好后从设置页面安装。
- Test Call 或客户通话进行期间禁止安装，避免中断通话。
- 本地 API key、商家资料、Agent、对话记录和日志都会保留。

更新包会进行加密签名验证，但 macOS 和 Windows 应用本身仍保持
unsigned。Draft 和 prerelease 不会进入 `latest` 更新通道。使用
`v0.4.x` 或更早版本的用户需要手动安装一次 `v0.5.0`，之后即可使用
自动更新。

开发者：

```bash
corepack enable
pnpm run dev:web
```

首次运行会创建后端虚拟环境、安装 Python 和桌面端依赖，然后启动 FastAPI 后端和 Vite 前端。打开 `http://127.0.0.1:5173/` 进行本地 UI 开发。

完整本地开发流程见 [Development](docs/DEVELOPMENT.md)。

## 当前状态

Listency 处于第一版 unsigned 公开发布阶段。推荐电话路径是 Twilio；Telnyx 仍为 experimental，后续版本可能移除或重新设计。

## 工作方式

<p align="center">
  <a href="assets/how-it-works.svg">
    <img src="assets/how-it-works.svg" alt="Listency 架构流程图" width="100%" />
  </a>
</p>

后端尽量保持薄：负责 session 管理、本地配置加载、工具回调、电话 webhook 处理和日志持久化。只有在 Test Call 或真实来电启动 AI session 时，才会调用外部 provider。

## 本地数据与隐私

- API key 和电话 provider 凭证保存在本地 `.env`。
- Sessions、transcripts、tool calls 和 phone records 保存在本地 SQLite。
- 打包版本会把本地数据保存在操作系统的应用数据目录。
- Business profile 文本和 prompts 默认保存在本地，只会在 active session 中发送给用户选择的 provider。
- 开发版公网隧道仅开放所选电话服务的回调和媒体流，并验证 Twilio 签名。
- Google 日历服务账号密钥会以明文存入本地 SQLite，请妥善保管数据库和备份。员工姓名和部门可能作为指令发给 AI 服务。

在 active session 中，provider API 仍可能接收音频、文本、prompt 和工具结果。使用真实客户数据前，请先阅读对应 provider 的数据政策。

## 文档

- [GitHub Releases](https://github.com/Talen-520/Listency/releases)
- [Unsigned Build Testing](docs/ALPHA_TESTING.md)
- [Phone Setup](docs/PHONE_SETUP.md)
- [Unsigned Release Workflow](docs/RELEASE.md)
- [Development](docs/DEVELOPMENT.md)

面向开发 agent 的架构、设计和开发说明保存在本地 ignored `.agent/` 目录中。

## 贡献

本仓库仍处于早期阶段，聚焦的小 issue 和小型 PR 最容易 review。请保持 local-first 的设计原则，不要提交 secret 或客户数据；当行为发生变化时，请同步更新 `README.md` 或 `docs/`。

## License

Apache License 2.0. See `LICENSE`.
