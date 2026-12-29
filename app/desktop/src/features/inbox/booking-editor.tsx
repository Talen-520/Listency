import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Field } from "@/components/field";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { api, type Reservation } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import type { FollowUpTask } from "@/lib/types";

const labels = {
  en: [
    "Booking",
    "Start",
    "End",
    "Confirm booking",
    "Reschedule",
    "Cancel booking",
    "Cancel this booking?",
    "Customer consented to SMS. Send update to",
    "Saved",
    "Saved, SMS failed",
    "SMS queued",
    "Confirmed",
    "Cancelled",
  ],
  zh: [
    "预约",
    "开始",
    "结束",
    "确认预约",
    "改期",
    "取消预约",
    "确定取消此预约？",
    "客户已同意接收短信，发送通知至",
    "已保存",
    "已保存，短信发送失败",
    "短信已提交",
    "已确认",
    "已取消",
  ],
  ja: [
    "予約",
    "開始",
    "終了",
    "予約確定",
    "日時変更",
    "予約取消",
    "予約を取り消しますか？",
    "SMS 受信に同意済み。送信先",
    "保存済み",
    "保存済み、SMS 送信失敗",
    "SMS 送信待ち",
    "確定済み",
    "取消済み",
  ],
};

function localDate(value: string, zone: string) {
  const parts = new Intl.DateTimeFormat("sv-SE", {
    timeZone: zone || undefined,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).formatToParts(new Date(value));
  const fields = Object.fromEntries(parts.map((p) => [p.type, p.value]));
  return `${fields.year}-${fields.month}-${fields.day}T${fields.hour}:${fields.minute}`;
}

export function BookingEditor({
  task,
  onChange,
  proposed,
  expectedVersion,
  onSaving,
}: {
  task?: Pick<FollowUpTask, "id" | "caller_phone">;
  onSaving?: (saving: boolean) => void;
  proposed?: { start: string; end: string };
  expectedVersion?: string;
  onChange: (id: number, confirmed: boolean, saved: Reservation | null) => void;
}) {
  const { language, t } = useI18n();
  const l = labels[language];
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [notes, setNotes] = useState("");
  const recipient = task ? task.caller_phone : phone.trim();
  const [confirmCancel, setConfirmCancel] = useState(false);
  const [loadError, setLoadError] = useState(false);
  const [booking, setBooking] = useState<Reservation | null>();
  const [zone, setZone] = useState("");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [sms, setSms] = useState(false);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let active = true;
    void Promise.all([task ? api.reservation(task.id) : { booking: null }, api.businessHours()])
      .then(([result, hours]) => {
        if (!active) return;
        const tz = hours.config.timezone;
        setZone(tz);
        const times = proposed ?? result.booking;
        setStart(times ? localDate(times.start, tz) : "");
        setEnd(times ? localDate(times.end, tz) : "");
        setBooking(result.booking);
      })
      .catch(() => {
        if (active) setLoadError(true);
      });
    return () => {
      active = false;
    };
  }, [task?.id, proposed]);

  if (loadError)
    return (
      <p role="alert" className="text-sm text-destructive">
        {t("calendar.error")}
      </p>
    );
  if (booking === undefined) return <p className="text-sm text-muted-foreground">{t("common.loading")}</p>;
  if (expectedVersion !== undefined && expectedVersion !== (booking?.event_id ?? "")) {
    return (
      <p role="alert" className="text-sm text-destructive">
        {t("calendar.changed")}
      </p>
    );
  }

  async function save(cancel: boolean) {
    setBusy(true);
    onSaving?.(true);
    try {
      const result = task
        ? await api.manageBooking(task.id, { version: booking?.event_id || "", start, end, cancel, sms })
        : await api.createBooking({ name, phone, notes, start, end, sms });
      setBooking(result.booking);
      const id = task?.id ?? result.booking?.task_id;
      if (id !== undefined) onChange(id, Boolean(result.booking), result.booking);
      setSms(false);
      setConfirmCancel(false);
      if (cancel) {
        setStart("");
        setEnd("");
      }
      if (result.sms === "failed") toast.error(l[9]);
      else toast.success(result.sms === "queued" ? l[10] : cancel ? l[12] : l[8]);
    } catch (e) {
      const message = e instanceof Error ? e.message : String(e);
      const errors: Record<string, string> = {
        "Time already booked.": "calendar.conflict",
        "Choose valid future dates and check the business timezone.": "calendar.invalid",
        "Booking changed. Reopen the request.": "calendar.changed",
        "Time unavailable in Google Calendar.": "calendar.googleBusy",
        "Refresh Google Calendar before editing.": "calendar.googleChanged",
      };
      toast.error(errors[message] ? t(errors[message]) : message);
    } finally {
      setBusy(false);
      onSaving?.(false);
    }
  }

  return (
    <fieldset disabled={busy} className="min-w-0 space-y-3 dark:[color-scheme:dark]">
      <legend className="text-sm font-medium">
        {booking ? l[11] : l[0]} · {zone || Intl.DateTimeFormat().resolvedOptions().timeZone}
      </legend>
      {booking && (
        <p className="text-sm text-muted-foreground">
          {localDate(booking.start, zone).replace("T", " ")} / {localDate(booking.end, zone).replace("T", " ")}
        </p>
      )}
      {!task && (
        <>
          <Field label={t("calendar.name")}>
            <Input required aria-label={t("calendar.name")} value={name} onChange={(e) => setName(e.target.value)} />
          </Field>
          <Field label={t("inbox.phone")}>
            <Input
              type="tel"
              aria-label={t("inbox.phone")}
              value={phone}
              onChange={(e) => {
                setPhone(e.target.value);
                setSms(false);
              }}
            />
          </Field>
          <Field label={t("calendar.notes")}>
            <Input aria-label={t("calendar.notes")} value={notes} onChange={(e) => setNotes(e.target.value)} />
          </Field>
        </>
      )}
      <Field label={l[1]}>
        <Input type="datetime-local" aria-label={l[1]} value={start} onChange={(e) => setStart(e.target.value)} />
      </Field>
      <Field label={l[2]}>
        <Input type="datetime-local" aria-label={l[2]} value={end} onChange={(e) => setEnd(e.target.value)} />
      </Field>
      {recipient && (
        <label className="flex gap-2 text-sm">
          <input type="checkbox" checked={sms} onChange={(e) => setSms(e.target.checked)} />
          {l[7]} {recipient}
        </label>
      )}
      {confirmCancel ? (
        <div className="flex flex-wrap gap-2">
          <p className="w-full text-sm">{l[6]}</p>
          <Button variant="destructive" onClick={() => void save(true)}>
            {t("calendar.confirmCancel")}
          </Button>
          <Button variant="outline" onClick={() => setConfirmCancel(false)}>
            {t("calendar.keep")}
          </Button>
        </div>
      ) : (
        <div className="flex flex-wrap gap-2">
          <Button
            onClick={() => void save(false)}
            disabled={
              (!task && !name.trim()) ||
              !start ||
              end <= start ||
              Boolean(booking && start === localDate(booking.start, zone) && end === localDate(booking.end, zone))
            }
          >
            {booking ? l[4] : l[3]}
          </Button>
          {booking && (
            <Button variant="outline" onClick={() => setConfirmCancel(true)}>
              {l[5]}
            </Button>
          )}
        </div>
      )}
    </fieldset>
  );
}
