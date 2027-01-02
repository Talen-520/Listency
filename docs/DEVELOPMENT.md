# Development

## Requirements

- Python 3.11+
- Node.js with Corepack enabled
- pnpm
- Rust and Cargo for Tauri
- PyInstaller when building distributable backend sidecars

## Recommended Local Development

```bash
corepack enable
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

If a compatible backend is already healthy on `127.0.0.1:8765`, the helper
reuses it. If the port is occupied by an older backend that is missing current
API routes, the helper stops with a stale-process message so you can restart the
current backend cleanly.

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
- phone tunnel sidecar behavior;
- packaged-app parity.

## Backend Tests

```bash
pnpm run test:backend
```

Backend coverage:

```bash
pnpm run test:backend:coverage
```

The coverage command runs `unittest` under `coverage.py`, fails below the
configured baseline, and writes `app/backend/coverage.xml`.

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
The old Gemini default resolves to the new default on read. Retired phone
providers are disabled; saving settings drops their obsolete configuration.

For installed-app checks, quit Listency and its backend before copying the
app data directory, including the hidden `.env` and `data/`. Keep this backup
private. Test on a copy and verify the active agent, Inbox, history and
settings after a second launch. The suite does not install an OS update.

## Manual Backend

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

The Tauri shell checks `127.0.0.1:8765` and starts a local backend automatically
when no backend is already running. During development, it falls back to
`app/backend/.venv` when no bundled sidecar is present.

For a browser-only frontend without the helper script:

```bash
cd app/desktop
pnpm run dev
```

Frontend URL:

```text
http://127.0.0.1:5173/
```

## Packaging Helpers

Build sidecars:

```bash
pnpm --dir app/desktop run backend:sidecar
pnpm --dir app/desktop run cloudflared:sidecar
```

Build a local Tauri bundle with sidecars:

```bash
pnpm --dir app/desktop run tauri:build:sidecar
```

Build only the Tauri shell:

```bash
pnpm --dir app/desktop run tauri:build
```

## Smoke Checks

Packaged backend sidecar:

```bash
pnpm --dir app/desktop run backend:sidecar:smoke
```

macOS launcher:

```bash
pnpm --dir app/desktop run macos:launcher:smoke
```

Windows launcher:

```bash
pnpm --dir app/desktop run windows:launcher:smoke
```

Backend WebSocket:

```bash
cd app/backend
source .venv/bin/activate
python ../../scripts/smoke_ws.py
```

## Required Check Matrix

Choose the smallest check set that covers the behavior changed.

Backend behavior changes:

- Applies to `app/backend/voice_agent/**`, backend tests, prompts, storage,
  tools, providers, phone, tunnel, config, and regression fixes.
- Run:

```bash
cd app/backend
python -m unittest discover -s tests
git diff --check
```

Frontend UI, i18n, or asset changes:

- Applies to `app/desktop/src/**`, `app/desktop/public/**`, and desktop UI
  assets.
- Run:

```bash
pnpm --dir app/desktop run build
git diff --check
```

Desktop shell, sidecar, packaging, or Tauri changes:

- Applies to `app/desktop/src-tauri/**`, sidecar scripts, launcher smoke
  scripts, bundle icons, and release packaging scripts.
- Run on macOS:

```bash
pnpm --dir app/desktop run build
pnpm --dir app/desktop run backend:sidecar
cargo test --manifest-path app/desktop/src-tauri/Cargo.toml
pnpm --dir app/desktop run backend:sidecar:smoke
pnpm --dir app/desktop run macos:launcher:smoke
git diff --check
```

- For Windows-specific behavior, push and verify
  `.github/workflows/windows-packaged-smoke.yml`.

GitHub Actions or release workflow changes:

- Applies to `.github/workflows/**`, `docs/RELEASE.md`, and release scripts.
- Run:

```bash
pnpm --dir app/desktop run backend:sidecar
cargo test --manifest-path app/desktop/src-tauri/Cargo.toml
git diff --check
```

Tauri validates configured `externalBin` files while compiling tests, so the
backend sidecar must exist before `cargo test` on a clean checkout. The CI
workflows preserve this order on both platforms.

- The platform smoke workflows validate packaged startup and retain diagnostic
  logs only. They do not publish duplicate installers or portable archives.
- Full macOS and Windows artifacts are generated only by the Release Draft
  workflow, which requires an explicit release tag matching the synchronized
  source version, such as `v0.5.0`.
- After pushing, verify the affected GitHub Actions workflow.

Documentation-only changes:

- Applies to `README.md`, translated README files, `docs/**`, and local
  agent/update notes.
- Run:

```bash
git diff --check
```

If a required check cannot run locally, include the reason in the PR, commit
note, or release handoff and rely on the matching CI workflow when available.

## Project Structure

```text
app/backend/
  voice_agent/
    config/       local .env and path helpers
    core/         runtime and session lifecycle
    phone/        Twilio adapter, media stream bridge and connection recovery
    providers/    OpenAI Realtime and Gemini Live transports
    storage/      SQLite persistence
    tools/        local tool registry and built-in tools

app/desktop/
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
update_logs/      commit-by-commit development notes
scripts/          helper scripts
```

Agent-facing notes are kept in the ignored `.agent/` directory.

## Commit Checklist

1. Run focused checks for the area changed.
2. Run `git diff --check`.
3. Add or update an `update_logs/YYYY-MM-DD-short-title.md` note.
4. Stage only intended files.
5. Commit and push when requested.
