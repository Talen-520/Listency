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

Listency answers your business phone on a Mac or Windows PC. Tell the assistant
your hours, services and booking rules. It can answer questions, transfer a
caller to a person or leave a request in your Inbox. **A booking request is
not a confirmed appointment.** Your team makes the final decision.

You don't need to host a server. You do need an internet connection, an OpenAI
or Gemini API key and, for incoming calls, a voice-enabled Twilio number.
Keep the computer awake, Listency open and the runtime and phone connection
running. You can test with a microphone before connecting a number.

## Key Features

**Released in [v0.5.1](https://github.com/Talen-520/Listency/releases/tag/v0.5.1)**

- Choose a voice and switch between saved agents. Conversation languages depend on the selected model.
- Set business hours, holiday closures and after-hours rules. Suggest candidate times and collect missing booking details.
- Review callbacks, booking requests and failed transfers in Inbox. Check transcripts, call outcomes and tool history in Logs.
- Review local analytics, run sample workflow checks and export diagnostics.

**On `main`, not in v0.5.1**

- First-call checklist, five agent templates, microphone waveform and a 1–60 minute call limit (default: 5).
- Dashboard shows today's calls and AI answer rate, plus pending work across days. The rate counts recorded calls that reached an AI session, not all carrier attempts.
- Route calls by staff member or department. Confirm, move or cancel bookings in the day/week Calendar. [Google Calendar and SMS](docs/PHONE_SETUP.md#staff-and-bookings) are optional.
- Compare 24 hours, 7 days or 30 days with the preceding period. Booking conversion counts requests still confirmed, excluding tests and manual entries when identifiable.
- Run or retry selected [workflow checks](docs/DEVELOPMENT.md#local-evaluations) without calling an AI service. Choose alerts for new requests, missed calls and staff follow-ups.
- Twilio is the only phone provider on `main`. [Automatic recovery](docs/PHONE_SETUP.md#automatic-recovery) restarts failed tunnels and updates webhooks for future calls.

## Quick Start

1. Download the **macOS or Windows ZIP** from [GitHub Releases](https://github.com/Talen-520/Listency/releases/latest). Extract it and follow the [installation and checksum guide](docs/ALPHA_TESTING.md). The apps are not OS-signed.
2. In **Settings**, save an OpenAI or Gemini API key, then select a provider, model and voice.
3. Fill in **Business Info**, choose an **Agent** and review its **Tools**.
4. Click **Start**. Use **Test Call** to check the microphone and the assistant's answers. End the test before taking calls.
5. In **Settings → Phone Connection**, choose Twilio, enter your Account SID, Auth Token and number, then click **Connect Phone**. This changes the number's incoming call routing. Wait for **Ready**, call the number and check **Logs**.

On `main`, save AI settings under **Settings → AI Providers** and phone settings separately under **Settings → Phone**. See [Phone Setup](docs/PHONE_SETUP.md).

## Automatic Updates

Packaged apps from v0.5.0 check for updates on startup and every 12 hours.
Use **Settings → Application Updates** (under **General** on `main`) to check
manually. Choose **Update Now** or **Later**. Installation is blocked during a
test or customer call. Older versions need a manual install of a current release.

The updater verifies signed packages from the latest published stable release,
not drafts or prereleases. This is separate from OS signing. Local data is
stored outside the app. [Back up your data](docs/DEVELOPMENT.md#upgrade-from-v051) before upgrading.

## How It Works

<p align="center">
  <a href="assets/how-it-works.svg">
    <img src="assets/how-it-works.svg" alt="Listency architecture flow diagram" width="100%" />
  </a>
</p>

## Local Data and Privacy

- The app stores credentials in a local `.env` and business data, transcripts, tasks and logs in SQLite. Protect both files and their backups.
- Local-first does not mean offline. The selected AI service receives audio, instructions and relevant tool results. Uncached voice previews also contact the service.
- Automatic phone setup uses cloudflared to deliver Twilio callbacks and call audio to the local backend. Calls that never reach Listency cannot generate missed-call alerts.
- On `main`, staff names and departments may be sent to the AI. A connected Google Calendar service account key is stored in plaintext in SQLite. Review [calendar and SMS data flows](docs/PHONE_SETUP.md#owner-approved-bookings) before enabling them.

## Development

From the repository root, with Python 3.11+, Node.js and pnpm:

```bash
pnpm run dev:web
```

Open the Vite URL (normally `http://127.0.0.1:5173/`). This starts the Python backend and browser UI without compiling Rust. Use `pnpm dev` for Tauri.

- [Development and tests](docs/DEVELOPMENT.md)
- [Architecture and data flow](docs/DEVELOPMENT.md#architecture)
- [Release workflow](docs/RELEASE.md)

Keep changes focused, update the relevant docs and never commit secrets or customer data.

## License

[Apache License 2.0](LICENSE).
