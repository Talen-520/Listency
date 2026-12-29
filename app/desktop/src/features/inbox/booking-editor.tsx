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

export function BookingEditor({ task, onChange }: { task: FollowUpTask; onChange: (id: number, confirmed: boolean) => void }) {
  const { language } = useI18n();
  const l = labels[language];
  const [booking, setBooking] = useState<Reservation | null>();
  const [zone, setZone] = useState("");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [sms, setSms] = useState(false);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    void Promise.all([api.reservation(task.id), api.businessHours()])
      .then(([result, hours]) => {
        const tz = hours.config.timezone;
        setZone(tz);
        if (result.booking) {
          setStart(localDate(result.booking.start, tz));
          setEnd(localDate(result.booking.end, tz));
        }
        setBooking(result.booking);
      })
      .catch((e) => toast.error(e.message));
  }, [task.id]);

  async function save(cancel: boolean) {
    if (cancel && !window.confirm(l[6])) return;
    setBusy(true);
    try {
      const result = await api.manageBooking(task.id, {
        version: booking?.event_id || "",
        start,
        end,
        cancel,
        sms,
      });
      setBooking(result.booking);
      onChange(task.id, Boolean(result.booking));
      setSms(false);
      if (cancel) {
        setStart("");
        setEnd("");
      }
      if (result.sms === "failed") toast.error(l[9]);
      else toast.success(result.sms === "queued" ? l[10] : cancel ? l[12] : l[8]);
    } catch (e) {
      toast.error(String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <fieldset disabled={busy || booking === undefined} className="min-w-0 space-y-3">
      <legend className="text-sm font-medium">
        {booking ? l[11] : l[0]} · {zone || Intl.DateTimeFormat().resolvedOptions().timeZone}
      </legend>
      {booking && (
        <p className="text-sm text-muted-foreground">
          {localDate(booking.start, zone).replace("T", " ")} / {localDate(booking.end, zone).replace("T", " ")}
        </p>
      )}
      <Field label={l[1]}>
        <Input type="datetime-local" value={start} onChange={(e) => setStart(e.target.value)} />
      </Field>
      <Field label={l[2]}>
        <Input type="datetime-local" value={end} onChange={(e) => setEnd(e.target.value)} />
      </Field>
      {task.caller_phone && (
        <label className="flex gap-2 text-sm">
          <input type="checkbox" checked={sms} onChange={(e) => setSms(e.target.checked)} />
          {l[7]} {task.caller_phone}
        </label>
      )}
      <div className="flex flex-wrap gap-2">
        <Button
          onClick={() => void save(false)}
          disabled={
            !start ||
            end <= start ||
            Boolean(booking && start === localDate(booking.start, zone) && end === localDate(booking.end, zone))
          }
        >
          {booking ? l[4] : l[3]}
        </Button>
        {booking && (
          <Button variant="outline" onClick={() => void save(true)}>
            {l[5]}
          </Button>
        )}
      </div>
    </fieldset>
  );
}
