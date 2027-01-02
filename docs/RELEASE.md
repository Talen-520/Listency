# Unsigned App And Signed Updater Workflow

Listency publishes unsigned macOS and Windows applications. Automatic update
packages are signed separately with a Tauri updater key so an installed app can
verify that a downloaded update was produced by this project.

The updater signature does not remove macOS Gatekeeper or Windows SmartScreen
warnings. Those require Apple Developer ID/notarization or Windows code signing,
which remain intentionally outside the current release.

## Updater Key

Listency already has an updater identity. Do **not** generate a new key for
a release. The public key lives in `app/desktop/src-tauri/tauri.conf.json`.
The corresponding private key is supplied through the repository Actions
secret `TAURI_SIGNING_PRIVATE_KEY`. A missing secret is a release blocker,
not a reason to replace the key. Never commit or print it.

## Version And Tag

Choose a **new, unused** semantic version. The version in the root
`package.json` may still match the previous release during development.
Check [existing releases and drafts](https://github.com/Talen-520/Listency/releases)
before preparing the candidate.

Replace `X.Y.Z` below with the agreed version. The sync command updates both
package manifests, Cargo.toml, the Tauri config and Python project/package
versions. Review and commit those changes before dispatching the workflow.

```bash
pnpm run version:sync -- --set X.Y.Z
pnpm run version:check
node scripts/sync_version.mjs --check --tag vX.Y.Z
pnpm run test:release
```

Do not reuse a published tag. If a release exists, the workflow replaces
its notes and same-named assets **without changing its published/draft state**.
Rerunning against a published tag can modify live downloads. For a retry
of an unpublished draft, confirm its target commit and recheck the notes.

## Create A Release

Open:

```text
Actions -> Release Draft -> Run workflow
```

Select the tested commit's branch and enter the matching `vX.Y.Z` tag.
Alternatively, pushing a `v*` tag starts the workflow. Do not do both.
New entries are drafts. Review the generated notes and prerelease flag before
publishing. A push to `main` alone does not create a release.

Both platform jobs run:

- version and release-script tests
- backend unit tests
- Rust unit tests
- frontend production build
- packaged backend sidecar smoke
- desktop launcher smoke
- Windows GUI-subsystem validation on Windows

## Release Assets

The draft contains two platform archives, `listency-macos-vX.Y.Z.zip`
(app ZIP and DMG if produced) and `listency-windows-vX.Y.Z.zip` (installer
and portable folder). Each includes `SHA256SUMS.txt`, `SIGNING_STATUS.txt`
and updater metadata. Verify `signed=false` and `updater_signed=true`.

Top-level assets include the macOS `.app.tar.gz` and Windows NSIS installer,
each with a detached `.sig`, plus `latest.json`, `RELEASE_NOTES.md`,
`SHA256SUMS-all.txt` (release downloads) and `SHA256SUMS-files.txt` (staged
files). Verify both targets in the manifest and test the extracted builds
using the [installed-app checklist](ALPHA_TESTING.md#installed-app-checklist).

The packaged app reads:

```text
https://github.com/Talen-520/Listency/releases/latest/download/latest.json
```

After validation, publish the draft as the repository's latest normal release.
Drafts and prereleases are not returned by GitHub's `/releases/latest/` route
and therefore are not offered to normal installed apps.

## Automatic Update Validation

`v0.5.0` is the first updater-capable Listency version. Users on `v0.4.x` or
earlier must manually install a current release once.

For every release after `v0.5.0`, validate on clean macOS and Windows machines:

1. Install the previous updater-capable version and create synthetic test data. Quit and [back up the app data](DEVELOPMENT.md#upgrade-from-v051).
2. Publish the new release as Latest.
3. Open **Settings → Application Updates** in v0.5.1, or **Settings → General** in builds with section tabs.
4. Confirm the new version and notes appear. Defer the update.
5. Start a Test Call and confirm installation is blocked.
6. End the call, start the update from Settings, and check download progress
   and restart into the new version.
7. Confirm API keys, business data, agents, SQLite logs, and phone configuration
   remain intact after reopening. Verify any [intentional migrations](DEVELOPMENT.md#upgrade-from-v051).
8. Confirm the backend starts online and exits when Listency closes.

CI checks for updater artifacts, nonempty signatures and distinct platform
targets. Only an installed-app test checks acceptance by the previous client.
Record both platforms separately. Synthetic database tests do not replace
this step.

For platform-specific installation warnings and file verification, see
[Unsigned Build Testing](ALPHA_TESTING.md#checksum-verification).
