# Phone Setup

For the [v0.5.1 download](https://github.com/Talen-520/Listency/releases/tag/v0.5.1),
use **Settings → Phone Connection**. The current `main` branch uses
**Settings → Phone** and supports Twilio only. After upgrading from a retired
provider the selection becomes Off. Existing call records are retained.

## Connect a Twilio number

1. Save an OpenAI or Gemini key, select an agent and complete a microphone
   **Test Call**. End the test. No Twilio number is needed for this step.
2. Choose a voice-enabled Twilio number you control. For a first test use a
   dedicated number. Record its previous voice URL and status callback before
   continuing: **Connect Phone changes both destinations**.
3. Select Twilio and automatic connection. Enter the Account SID, Auth Token
   and number with country code. Save the settings and choose **Connect Phone**.
4. Keep Listency open and the computer awake. Wait for **Ready**, then call the
   number. Check the latest outcome in Settings and the session in Logs.
5. To stop the tunnel, use **Stop Connection**, not the runtime button.
   This does not restore the number's previous routing. Restore it in Twilio
   if you are returning the number to another service.

Packaged builds include cloudflared. For source development, install it on
PATH or set `CLOUDFLARED_BIN`. The automatic tunnel is temporary. Check
readiness after restarting Listency and reconnect before taking calls.
On v0.5.1, reconnect manually if the tunnel address changes.

In `main`, non-local hosts can reach only signed Twilio callbacks and the
media WebSocket. Keep the original Host, path, query and signature header
when using a reverse proxy. Do not expose management endpoints.

## Automatic recovery

This applies to the development version, not the v0.5.1 downloads.

- After **Connect Phone** with valid settings, the running backend checks the
  connector every five seconds. It restarts an exited process. If the process
  is alive but disconnected, it first gives cloudflared time to reconnect.
  After three failed readiness checks it restarts the connector unless a phone
  session is active.
- When the tunnel address changes, Listency updates both Twilio's incoming
  voice URL and status callback. Failed writes are retried without replacing
  a healthy tunnel. Only successful updates are saved.
- Retries wait 5, 10, 20, 40, then 60 seconds between attempts. After three
  consecutive failures, Listency shows one alert per outage and continues
  retrying. **Settings > Phone** distinguishes connection problems from
  Twilio configuration errors. Background desktop alerts require notifications
  to be enabled and allowed. The in-app alert clears upon recovery.
- **Stop Connection**, changing connection settings or shutting down the
  backend stops retries. Click **Connect Phone** again to resume. Custom
  URLs are managed manually; update the URL and reconnect when it changes.

Recovery restores future inbound calls. It cannot resume a dropped call or
record calls that Twilio could not deliver. After an outage, verify readiness
and place a test call.

## Notifications

On `main`, **Settings → Notifications** controls booking requests, missed calls
and staff follow-ups. In-app alerts open the related Inbox task. Desktop
delivery is optional, requires OS permission and uses generic text while
the app is in the background. The first successful Inbox refresh establishes
a baseline, so existing tasks do not generate a burst of alerts.

Only calls reported to Listency can create missed-call tasks. A connection
outage alert describes the connection, not a count of callers who tried to
reach the number.

## Staff and bookings

These instructions apply to the development build, not the v0.5.1 downloads.
Start with the Dashboard checklist. Use **Agent** to create a template-based
assistant, review its tools, then check the microphone waveform in **Test Call**.
The call limit in **Settings → General** applies to new sessions only (default 5 minutes,
up to 60). Longer calls can increase provider usage.

### Staff transfers

1. Configure business hours and timezone. In **Settings > Staff**, add each staff member's
   unique name, department, international number (including +) and daily shift.
   A shift can cross midnight. Equal start and end times cover the full day.
2. Enable `transfer_call`. The app checks names first, then picks the first
   on-duty match for a department during business hours. Set a fallback number
   for unmatched requests. After-hours transfer rules still apply.
3. Test a successful transfer and an unanswered one. A failed Twilio dial
   result creates a callback in Inbox. Check that the tunnel stays connected:
   Twilio callbacks and the media handshake require a valid signature for
   the configured public URL. Reverse proxies must preserve the public Host,
   request path and signature header.

### Owner-approved bookings

1. Enter dated candidate slots in **Settings > Calendar**. The assistant can
   suggest slots and take requests. It cannot confirm a reservation by itself.
2. For optional Google conflict checks, enable the Google Calendar API in a
   Google Cloud project. Create a dedicated [service account](https://developers.google.com/identity/protocols/oauth2/service-account)
   and share **only the booking calendar** with its email, granting permission
   to make changes to events. In Settings, enter the Calendar ID and select the
   service account JSON key. The key is stored in plaintext in local SQLite.
   Do not share the file or database. Disconnecting does not revoke the key.
3. Open a request in **Inbox** or **Calendar > Pending bookings**, set start
   and end in the displayed business timezone (computer time if unset), and
   confirm. To book directly, select a time range in **Calendar** and enter
   the customer name. Drag a booking to move it or drag its bottom edge to
   change its duration. Review and save the proposed time, or close the panel
   to discard it. Open a booking to cancel it and confirm the cancellation. A
   connected calendar receives an event with the booking ID and times.
   Existing local bookings remain local. Reconnect the original calendar
   to manage its bookings. Disconnecting leaves existing events in place.
4. Send an English SMS update only with customer consent. Each action requires
   a new opt-in, a customer number with country code, and an SMS-enabled
   Twilio sender. Queued does not mean delivered. A failed SMS does not undo
   a saved booking.

Listency handles one booking at a time per time slot, not multiple rooms or
staff calendars. Marking an Inbox task done or dismissed does not cancel its booking.

### Google Calendar refresh

While Calendar is visible, Listency checks the displayed day or week about
every 30 seconds and on focus. Use Refresh to check immediately. This is not
an always-on background service. Other Google events appear as read-only busy
times without names or descriptions. They also filter candidate slots.

For linked bookings, Google time changes and explicit cancellations update
Listency without sending customer SMS. Moving a booking to another week can
be detected from either week. Conflicting changes, unsupported changes such
as converting to a recurring series, or missing events are not treated as
cancellations. Check highlighted bookings in Google Calendar and refresh
after resolving differences. If Google cannot be reached, local bookings
remain visible. Verify Google Calendar before retrying an interrupted write.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Cannot connect | Check the backend on Dashboard, then the phone setup guide, number, credentials and connector in Settings. |
| Ready but no call in Logs | Compare the current tunnel with both Twilio callbacks. Check Twilio call records and Debugger for delivery errors. |
| Call connected but no answer | Check the associated session, AI key, provider status and end reason. Repeat a microphone test to isolate the AI provider. |
| Transfer failed | Check business hours, shift, destination and the dial result. Review the callback task in Inbox. |

For live validation after reconnect, use the [installed-app checklist](ALPHA_TESTING.md#live-phone-checks).
Never include credentials, caller numbers or raw transcripts in an issue.
