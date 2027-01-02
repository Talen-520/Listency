# Unsigned Build Testing

## Choose a download

Use [GitHub Releases](https://github.com/Talen-520/Listency/releases/latest).
Regular CI smoke runs retain diagnostic logs, not installers. Select the ZIP
for your OS and version, verify its checksum below, then extract it. Check `UPDATER_TARGET.txt` for the
architecture built for that release.

- **macOS**: `listency-macos-vX.Y.Z.zip` contains `Listency-macos.zip`.
  Extract the inner ZIP and move Listency.app to Applications, or install from
  the DMG if included. The standalone `.app.tar.gz` is for the updater.
- **Windows**: `listency-windows-vX.Y.Z.zip` contains the setup EXE and a
  `portable/` folder. Run the installer or keep the portable folder intact and
  start `portable/Listency.exe`. Moving just the EXE loses the backend and
  cloudflared. The standalone setup EXE is also available on the release page.

## Checksum verification

Before opening the app, compare the ZIP's SHA-256 with its entry in
`SHA256SUMS-all.txt` from the same release. Match the filename after
`release-assets/`. Replace the example version below with your download's
version. If the hash differs, stop and download again.

```bash
shasum -a 256 listency-macos-v0.5.1.zip
```

```powershell
Get-FileHash .\listency-windows-v0.5.1.zip -Algorithm SHA256
```

Inside the extracted folder, `SHA256SUMS.txt` covers the platform files.
On macOS run `shasum -a 256 -c SHA256SUMS.txt` there. On Windows compare
`Get-FileHash .\portable\Listency.exe -Algorithm SHA256` to the corresponding
entry. A matching checksum is not a publisher signature. Use the following
steps only for a verified download you trust, never for a malware detection.

## macOS Unsigned Builds

Unsigned macOS builds may trigger Gatekeeper warnings such as `"Listency"
is damaged and can't be opened`.

For builds downloaded from this repository, remove the downloaded quarantine
flag only from the verified app. Replace the example path with its location:

```bash
xattr -dr com.apple.quarantine /path/to/Listency.app
```

## Windows Unsigned Builds

Unsigned Windows builds may show browser, Defender, or SmartScreen trust
warnings.

For builds downloaded from this repository, open PowerShell in the extracted
release folder and remove the Mark-of-the-Web flag from the installer or
portable app:

```powershell
# Installer only (adjust the filename for your release)
Unblock-File .\Listency_0.5.1_x64-setup.exe

# Or, for the verified portable folder only
Get-ChildItem .\portable -File -Recurse | Unblock-File
```

## Installed-app checklist

1. Close other Listency instances and developer backends. Start the installed
   app, check that the UI renders and the backend becomes online.
2. Save test credentials, select a voice and agent, and try Start and Stop.
3. Start again, allow microphone access, verify two-way audio and end a test.
   Confirm the session appears in Logs.
4. Quit and reopen. Check settings and history. Confirm an app-owned backend
   exits when you quit. A reused backend is managed separately.
5. For an upgrade, follow [automatic update validation](RELEASE.md#automatic-update-validation).
   Record OS, architecture, previous and new versions, and pass/fail evidence.
   Do not attach private data.

## Live phone checks

Use a dedicated number and test credentials. These are manual checks for
the development candidate, not outcomes guaranteed by the automated tests.

- Follow [Phone Setup](PHONE_SETUP.md) and place repeated calls. Check both
  caller and AI hangup, a transfer and an unanswered transfer.
- Check that a booking request appears once, remains pending until approved,
  and can be rescheduled and cancelled. Test optional Google changes and
  SMS separately using controlled accounts and consenting recipients.
- Enable desktop alerts, grant permission, background the app and generate a
  new follow-up. Confirm no caller details appear in the notification.
- Between calls, interrupt and restore connectivity. Verify recovery, check
  both Twilio URLs if the tunnel changed, then place a new call. Use Stop
  Connection and confirm automatic retries stop. Restore prior routing.
