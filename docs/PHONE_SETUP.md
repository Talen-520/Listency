# Phone Setup

Phone support is required for real inbound calls. Twilio is the recommended
provider for the first public release and has been tested through the automatic
tunnel path. Telnyx Call Control media streaming remains experimental and is not
recommended for production use yet.

## How Automatic Phone Setup Works

Packaged Listency builds include a cloudflared sidecar. When the user chooses
Connect Phone:

1. The local backend starts a public cloudflared tunnel.
2. The development build allows only the selected provider's inbound callbacks
   and media stream on the public host. Local phone management APIs stay private.
3. The selected phone provider webhook is updated to the current tunnel URL.
4. An inbound call starts a realtime session only when the phone provider sends
   the call/media events.

Normal local app APIs remain blocked from the public tunnel host.

## Twilio Setup

Required values in Settings:

- Account SID
- Auth Token
- Twilio phone number

Then:

1. Choose Twilio as the phone provider.
2. Save Settings.
3. Choose Connect Phone.
4. Wait for tunnel and webhook readiness.
5. Call the Twilio number.
6. Use the Phone Setup Guide in Settings to confirm the latest call reached
   Listency and did not end with a provider or network failure.

Twilio trial accounts may restrict calls to verified caller IDs. Paid accounts
can receive calls from normal caller numbers once the number and voice
capabilities are configured.

## Staff and bookings

These instructions apply to the development build, not the v0.5.1 downloads.
Start with the Dashboard checklist. Use **Agent** to create a template-based
assistant, review its tools, then check the microphone waveform in **Test Call**.
The call limit in **Settings** applies to new sessions only (default 5 minutes,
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

## Logs And Debugging

Use:

- Settings phone status for connection/provisioning state
- Settings Phone Setup Guide for the next setup or test step
- Settings phone outcome summary for the latest call result and recent 24-hour failure count
- Dashboard readiness for backend/runtime/provider checks
- Logs for owner-readable phone outcomes, suggested next steps, and linked session detail
- Twilio Debugger panel for recent Twilio webhook/API alerts

Useful outcomes to confirm during testing:

- caller hangup
- AI hangup
- provider failure
- tunnel or webhook provisioning failure
- realtime provider failure

## Telnyx Status

Telnyx support is experimental proof of concept:

- Call Control webhook route exists.
- Media stream websocket route exists.
- Runtime connection path is wired to the existing realtime session manager.

Real Telnyx inbound call validation is deferred. Telnyx may also require
account, identity, number, or use-case verification depending on region and
number type, so Twilio remains the public release path for now.
