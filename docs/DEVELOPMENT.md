# Development

## Requirements

- Python 3.11+
- Node.js (CI uses 22) and pnpm 10.33.2, as pinned in the root `package.json`.
  If using Corepack, run `corepack enable` once. An existing pnpm installation also works.
- Only for desktop builds: Rust, Cargo and the native Tauri toolchain.
- Only for packaging: PyInstaller in the Python environment used by the sidecar builder.

Run command blocks from the repository root unless noted. These instructions
describe `main`; the [published app](https://github.com/Talen-520/Listency/releases/latest)
may have different settings and features.

## Recommended Local Development

```bash
pnpm run dev:web
```

`pnpm run dev:web` runs the developer setup first, then starts the browser-based
development loop. On the first run it:

- creates `app/backend/.venv` when missing;
- installs Python dependencies from `app/backend/requirements.txt`;
- installs desktop dependencies in `app/desktop`;
- starts the FastAPI backend on `127.0.0.1:8765`;
- starts the Vite frontend on `127.0.0.1:5173`.

After the first run, unchanged dependencies are skipped. Use this mode for most
React, shadcn, Tailwind, and page-level UI work because browser DevTools and
Vite HMR are faster than the full Tauri shell loop.

Use the URL printed by Vite if 5173 is occupied. The backend stays on 8765.
The helper reuses a process if both `/health` and `/agents` succeed. This does
not verify every route or enable reload on the reused process. If you see old
behavior or a port conflict, identify and quit the old Listency instance
before retrying. Ctrl+C stops only processes started by this helper.

## Full Desktop App Verification

```bash
pnpm dev
```

`pnpm dev` uses the same setup step, then starts the Tauri development app.
Use it when you need to verify desktop behavior:

- backend autostart and shutdown;
- microphone permissions;
- app data paths;
- native window, app icon, and dock behavior;
- native notifications and shell integration.

Development is not an installed-app test. Verify the bundled backend,
cloudflared and updater separately with a [packaged build](ALPHA_TESTING.md).

## Backend Tests

```bash
pnpm run test:backend
```

Backend coverage:

```bash
pnpm run test:backend:coverage
```

The coverage command runs `unittest` under `coverage.py`, fails below the
40% threshold in `app/backend/pyproject.toml`, and writes `app/backend/coverage.xml`.

### Local evaluations

Open **Evaluations** to run all ten scenarios, select a subset or retry failed
checks. The runner creates an isolated SQLite database per scenario and saves
the results in the app database. Review the tool calls and tasks, not just
the pass count. These checks do not evaluate live model responses or exercise
a phone network.

### Twilio integration tests

Run just the phone lifecycle suite with the backend virtual environment active:

```bash
cd app/backend
python -m unittest discover -s tests -p "test_twilio_integration.py" -v
```

These tests send signed HTTP and WebSocket events through the FastAPI app,
follow the stream URL returned in TwiML, and exercise audio conversion,
session management, tools, Inbox tasks and call records in temporary SQLite
databases. The realtime provider and Twilio REST requests are simulated.
No live credentials, tunnel or running server are needed.

The standard backend test command and CI already discover this suite. It
does not verify carrier delivery, network recovery or live model responses.

### Upgrade from v0.5.1

With the backend virtual environment active, run:

```bash
cd app/backend
python -m unittest discover -s tests -p "test_upgrade_v051.py" -v
```

The suite uses a synthetic shop exported from the released backend
(`f8033bd`). Keep the SQL and example settings in `tests/fixtures/` independent
of the current schema. Never substitute a customer's database or credentials.
Tests check the original fields across two launches, a failed migration and
retry, settings saves, and the booking lifecycle.

The backend upgrades SQLite in place in a single transaction. Old booking
requests stay in Inbox until explicitly confirmed. Test-call tasks are marked
using the original session records. If those logs were already cleared before
the upgrade, the tasks remain available but may count as real requests.
On `main`, the previous Gemini default (`gemini-3.1-flash-live-preview`)
resolves to `gemini-3.8-live` on read. OpenAI defaults to `gpt-realtime-2.1`. Retired phone
providers are disabled; saving settings drops their obsolete configuration.

For installed-app checks, quit Listency and its backend before copying the
app data directory, including the hidden `.env` and `data/`:

- macOS: `~/Library/Application Support/com.voiceagent.local/`
- Windows: `%LOCALAPPDATA%\com.voiceagent.local\`

Keep this backup private. Test on a copy and verify the active agent, Inbox, history and
settings after a second launch. The suite does not install an OS update.

## Manual Backend

The following shell commands use macOS syntax. In Windows PowerShell, use
`py -3 -m venv .venv` and `.\.venv\Scripts\Activate.ps1` instead.

```bash
cd app/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn voice_agent.main:app --host 127.0.0.1 --port 8765 --reload
```

## Manual Desktop

```bash
cd app/desktop
pnpm install
pnpm run tauri:dev
```

Tauri scans loopback ports 8765 through 8785 before starting a backend.
It can reuse an existing instance. See [Architecture](#architecture) for the
selection rules and data paths.

For a browser-only frontend without the helper script, start the manual backend
first, then use a second terminal:

```bash
cd app/desktop
pnpm run dev
```

Frontend URL:

```text
http://127.0.0.1:5173/
```

## Packaging Helpers

Run `pnpm run setup` first. Install PyInstaller into the backend environment
(`app/backend/.venv/bin/python -m pip install pyinstaller`, or
`app\backend\.venv\Scripts\python.exe -m pip install pyinstaller` on Windows).
Use the same unsigned build steps as platform smoke CI. No updater key is needed.

```bash
pnpm --dir app/desktop run backend:sidecar
cargo test --manifest-path app/desktop/src-tauri/Cargo.toml
pnpm --dir app/desktop run backend:sidecar:smoke
pnpm --dir app/desktop run cloudflared:sidecar
```

Quit running Listency instances before launcher smoke tests. Use a test OS
account, since the launcher uses the normal application data directory.

**macOS**

```bash
pnpm --dir app/desktop exec tauri build --no-sign --bundles app
pnpm --dir app/desktop run macos:launcher:smoke
```

If a different service owns 8765, set `LISTENCY_SMOKE_PORT` to the first free
port through 8785. This changes the smoke probe, not the launcher's choice.

**Windows** (leave 8765 free for the probe)

```powershell
pnpm --dir app/desktop exec tauri build --no-sign --bundles nsis
pnpm --dir app/desktop run windows:portable
pnpm --dir app/desktop run windows:subsystem:check
pnpm --dir app/desktop run windows:launcher:smoke
```

These tests check startup and shutdown, not actual carrier calls or an OS
upgrade. For signed updater artifacts see the [release workflow](RELEASE.md).

## Required Check Matrix

Run `git diff --check` for every change. Combine rows when a change spans areas.

| Change | Local verification |
| --- | --- |
| Backend, prompts, storage, phone or tests | `pnpm run test:backend`; use `pnpm run test:backend:coverage` for coverage |
| Desktop UI, translations or desktop assets | `pnpm run build` |
| Tauri, sidecars, packaging or launcher | Frontend build and [packaging helpers](#packaging-helpers) on the target OS |
| Workflows, release scripts or release guide | `pnpm run version:check`, `pnpm run test:release`, build the backend sidecar **before** Cargo tests (Tauri validates the external binary) |
| Other documentation | Check local links, anchors and examples |

On pushes and pull requests to `main`, macOS and Windows packaged smoke skip
changes limited to Markdown, `docs/` and root `assets/`. They retain diagnostic
logs, not installers. Coverage runs for backend changes, backend test scripts,
root `package.json` or the coverage workflow. All three can also be dispatched
manually. Release Draft is separate; a regular branch push does not publish an app.

## Architecture

- **Startup.** `app/desktop/src-tauri/src/lib.rs` reuses a backend reporting
  `listency-backend` (and connector availability if cloudflared is bundled).
  Otherwise it launches the backend on the first available port in 8765–8785.
  React obtains the URL through `backend_base_url`. Closing the app stops a
  backend it started, not an independently running process.
- **Data.** Source runs default to the repository root. The packaged sidecar
  sets `VOICE_AGENT_ROOT` to the OS local app data directory for
  `com.voiceagent.local`. That root contains `.env` and
  `data/voice_agent.sqlite3`. Keep both private. Settings uses `PATCH /config`
  for independent provider and phone saves; tool switches and call duration
  live in SQLite.
- **Audio.** Test Call opens a local WebSocket. Twilio instead posts a signed
  inbound webhook and opens a signed media WebSocket through the tunnel.
  The phone bridge converts 8 kHz mu-law to provider PCM and back. Both paths
  use `SessionManager`, the active agent, business hours and enabled tools.
  The configured time limit is captured when a session starts.
- **Recovery.** Provider reconnect during a session and [phone tunnel recovery](PHONE_SETUP.md#automatic-recovery)
  are separate. Only Twilio inbound, status, dial-result and media routes
  accept non-local hosts. Preserve the public Host header through any proxy.
- **Bookings.** Tools capture requests. Owner actions create, move or cancel
  reservations. Google changes reconcile for the visible date range. SMS is
  opt-in per action, not sent on inbound calendar changes.
- **Reporting.** Dashboard uses business-local midnight (computer timezone
  fallback). Inbox keeps earlier open work. Analytics compares consecutive
  equal-length windows. See [notification limits](PHONE_SETUP.md#notifications).

## Project Structure

```text
app/backend/
  voice_agent/
    main.py       FastAPI routes, service wiring and public-host restrictions
    analytics.py  call trends and conversion metrics
    evaluations.py isolated workflow checks
    calendar/     availability, reservations and Google synchronization
    config/       local .env and path helpers
    core/         runtime and session lifecycle
    phone/        Twilio adapter, media stream bridge and connection recovery
    providers/    OpenAI Realtime and Gemini Live transports
    storage/      SQLite persistence
    tools/        local tool registry and built-in tools
    tunnel/       cloudflared process and readiness checks

app/desktop/
  src/App.tsx     application state and page routing
  src/app/        shell and navigation
  src/assets/     UI brand icon and runtime animation assets
  src/features/   page-level UI
  src/hooks/      app data, session detail, and realtime test side effects
  src/components/ shared UI components
  src/components/ui/
                  shadcn-style primitives
  src/lib/        API, types, audio, formatting, runtime helpers
  src-tauri/      native Tauri shell and generated bundle icons

docs/             public project documentation
scripts/          developer setup, smoke checks and release helpers
```

## Before Pushing

Review the staged diff and run `git diff --cached --check`. Keep credentials,
customer records, build outputs and local notes out of commits. Report any
checks you could not run, and verify the relevant CI jobs after pushing.
