<p align="center">
  <img src="assets/Listency.png" alt="Listency" width="520" />
</p>

<h1 align="center">Listency</h1>

<p align="center">
Local-first desktop app for running an AI phone assistant for small businesses.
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

## Interface Preview

<details open>
  <summary><strong>Dark Theme</strong></summary>
  <br />
  <a href="assets/dark.png">
    <img src="assets/dark.png" alt="Listency dark theme dashboard" width="100%" />
  </a>
</details>

<details>
  <summary><strong>Light Theme</strong></summary>
  <br />
  <a href="assets/light.png">
    <img src="assets/light.png" alt="Listency light theme dashboard" width="100%" />
  </a>
</details>

## What Is Listency?

Listency helps small businesses run an AI phone assistant from a local desktop app.

With Listency, a shop, hotel, restaurant, salon, clinic, or service business can connect a phone number to an AI voice agent that answers customer calls, explains business information, collects booking details, handles common requests, transfers calls when needed, and saves conversation records for later review.

It is built for non-technical business owners who want a simple control panel instead of a custom backend, cloud dashboard, or call center setup.

Listency runs locally on macOS and Windows. API keys, business information, transcripts, tool calls, and logs stay on the user’s machine. When phone support is enabled, Listency creates a temporary secure tunnel so Twilio can send inbound calls to the local app.

## Key Features

- AI phone assistant for inbound customer calls
- Run voice agent on your own machine, no need to host elsewhere, stop anytime.
- Microphone test mode before connecting a real phone number
- Multilingual voice conversations, depending on the selected AI provider and model
- Local business knowledge base for hours, services, pricing, policies, FAQs, and booking rules
- Booking detail collection with candidate availability checks, missing-info checks, and staff confirmation boundaries
- Call transfer support for conversations that need a human
- AI-ended calls when the conversation is complete
- Follow-up inbox and optional desktop alerts for tasks that need owner attention
- Conversation transcripts, tool call history, phone call history, and runtime logs
- Local analytics for call outcomes, follow-up requests, tool usage, and owner-visible issues
- Local evaluation center to check core agent workflows before live call testing
- Diagnostics export for troubleshooting provider, phone, and runtime issues
- Local-first storage for API keys, business data, logs, and transcripts
- Desktop app experience for macOS and Windows
- Twilio phone number connection with automatic secure tunnel setup

**In development (not in v0.5.1):** first-call setup, five agent templates,
live microphone waveform, adjustable call limits, staff routing and owner-approved
bookings with optional Google Calendar and Twilio SMS. See the
[setup guide](docs/PHONE_SETUP.md#staff-and-bookings) before connecting services.
In the development build, save API keys and models under **Settings > AI Providers**
and phone credentials under **Settings > Phone**. Each section saves separately.
Call limits and app updates are under **General**.

The development Dashboard shows calls since midnight in your business timezone
(computer time if unset). The AI answer rate counts recorded phone calls that
reached an AI session, not all attempts at your carrier or resolved issues.
Pending bookings and callbacks include earlier days. Select a count to open
the matching Inbox queue or a recent request to review its details.

The development **Calendar** shows confirmed Listency bookings by day or week.
Select a free slot to add a booking, or open **Pending bookings** to confirm a
caller’s request. Drag to reschedule or resize an appointment, then review and
save the new time. Select a booking to cancel it.
With Google Calendar connected, the visible day or week refreshes about every
30 seconds. Other Google events appear as read-only busy times. Linked bookings
reflect Google time changes and explicit cancellations without sending SMS.

In the development **Evaluations** page, run all 10 workflow checks or select
individual scenarios. Open a saved run to review tool calls and follow-up tasks
or retry failed checks. Each check uses isolated sample data. These checks do
not call customers, contact AI providers, or grade your agent’s live responses.

In the development build, **Analytics** compares the last 24 hours, 7 days, or
30 days with the preceding period of the same length. See call trends and peak
hours in your business time zone. Booking conversion is the share of requests
received in each period that are still confirmed. Cancellations count toward
requests only. Tests and manually added bookings are excluded.

In the development build, **Settings → Notifications** lets you choose alerts
for new booking requests, missed calls and staff follow-ups. Open an in-app
alert to review the item in Inbox. Optional desktop alerts hide customer
details and require Listency to be running. Missed calls depend on the phone
provider notifying Listency; calls that never reach the app cannot be detected.

## Quick Start

For users:

1. Download a packaged Listency build from
   [GitHub Releases](https://github.com/Talen-520/Listency/releases).
2. Open the desktop app.
3. Add OpenAI and/or Gemini API keys in Settings, then hit save.
4. Choose a provider, model, and voice.
5. Fill in Business Info, then choose or edit an Agent prompt. You can save multiple agents for different call flows.
6. Start Runtime by clicking the top-right `Start` button. It will turn into `Stop`.
7. Connect a phone provider for real inbound calls. Twilio is the recommended
   path for the first public release: add your Twilio Account SID, Auth Token,
   and phone number in Settings, click "Connect Phone", then call the configured
   number.

Telnyx remains experimental and is not recommended for production use in the
first public release.

### Unsigned Release Trust Prompts

Current public builds are unsigned by design. Only use the following commands
for builds downloaded from this repository.

If macOS shows `"Listency" is damaged and can't be opened`, remove the
download quarantine flag after extracting or installing the app:

```bash
xattr -dr com.apple.quarantine /path/to/Listency.app
```

If Windows blocks the downloaded installer or portable app, open PowerShell in
the extracted release folder and remove the Mark-of-the-Web flag:

```powershell
Unblock-File .\Listency_*_x64-setup.exe
Get-ChildItem .\portable -Recurse | Unblock-File
```

These prompts are expected for unsigned builds.

## Automatic Updates

Packaged Listency apps starting with `v0.5.0` check the latest published GitHub
Release shortly after startup and every 12 hours while the app stays open. You
can also check manually from `Settings -> Application Updates`.

- Choose `Update Now` to download, verify, install, and restart.
- Choose `Later` to keep working and install from Settings when ready.
- Installation is blocked while a Test Call or customer call is active.
- Local API keys, business data, agents, transcripts, and logs are preserved.

Updater packages are cryptographically signed even though the macOS and Windows
apps remain unsigned at the operating-system level. Draft and prerelease builds
are not offered by the `latest` update channel. Users on `v0.4.x` or earlier
must install `v0.5.0` manually once; automatic updates apply from that version
forward.

For developers:

```bash
corepack enable
pnpm run dev:web
```

The first run creates the backend virtual environment, installs Python and
desktop dependencies, then starts the FastAPI backend and Vite frontend.
Open `http://127.0.0.1:5173/` for local UI development.

See [Development](docs/DEVELOPMENT.md) for the full local workflow.

## Current Status

Listency is in its first public unsigned release stage. The recommended phone
path is Twilio; Telnyx remains experimental and may be removed or redesigned in
a later release.

## How It Works

<p align="center">
  <a href="assets/how-it-works.svg">
    <img src="assets/how-it-works.svg" alt="Listency architecture flow diagram" width="100%" />
  </a>
</p>

The backend intentionally stays thin: session management, local config loading,
tool callbacks, phone webhook handling, and log persistence. Provider calls
happen only when a Test Call or inbound phone call starts an AI session.

## Local Data And Privacy

- API keys and phone-provider credentials are stored in a local `.env`.
- Sessions, transcripts, tool calls, and phone records are stored in local SQLite.
- Packaged builds store local data in the operating system app data directory.
- Business profile text and prompts stay local until sent to a selected provider
  during an active session.
- The development build restricts the public tunnel to the selected provider's
  callbacks and media stream. It validates Twilio signatures.
- A connected Google Calendar service account key is stored unencrypted in local
  SQLite. Protect the database and its backups. Staff names and departments can
  be included in AI instructions.

Provider APIs may still receive audio, text, prompts, and tool results during
active sessions. Review each provider's data policy before using real customer
data.

## Documentation

- [GitHub Releases](https://github.com/Talen-520/Listency/releases)
- [Unsigned Build Testing](docs/ALPHA_TESTING.md)
- [Phone Setup](docs/PHONE_SETUP.md)
- [Unsigned Release Workflow](docs/RELEASE.md)
- [Development](docs/DEVELOPMENT.md)

Agent-facing architecture, design, and development notes are kept locally in the
ignored `.agent/` directory.

## Contributing

This repository is early, so focused issues and small pull requests are easiest
to review. Please keep the local-first design intact, avoid committing secrets
or customer data, and update `README.md` or `docs/` when behavior changes.

## License

Apache License 2.0. See `LICENSE`.
