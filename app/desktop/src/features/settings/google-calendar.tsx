import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Field } from "@/components/field";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { api } from "@/lib/api";
import { useI18n } from "@/lib/i18n";

export function GoogleCalendar() {
  const { language } = useI18n();
  const labels = {
    en: [
      "Connect",
      "Disconnect",
      "Calendar ID",
      "Service account JSON",
      "Disconnect Google Calendar? Existing events will remain.",
    ],
    zh: ["连接", "断开连接", "日历 ID", "服务账号 JSON", "断开 Google 日历？现有日程将保留。"],
    ja: [
      "接続",
      "接続解除",
      "カレンダー ID",
      "サービスアカウント JSON",
      "Google カレンダーとの接続を解除しますか？既存の予定は残ります。",
    ],
  }[language];
  const [id, setId] = useState("");
  const [connected, setConnected] = useState<string>();
  const [file, setFile] = useState<File>();
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    void api
      .googleCalendar()
      .then((c) => setConnected(c.id))
      .catch((e) => toast.error(e.message));
  }, []);
  async function save() {
    if (connected && !window.confirm(labels[4])) return;
    setBusy(true);
    try {
      const result = await api.saveCalendar(connected ? "" : id.trim(), file ? await file.text() : "");
      setConnected(result.id);
      setFile(undefined);
      setId("");
    } catch (e) {
      toast.error(String(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <fieldset disabled={busy || connected === undefined} className="mt-4 space-y-3 min-w-0">
      <legend className="text-base font-medium">Google Calendar</legend>
      {connected ? (
        <p className="text-sm break-all">{connected}</p>
      ) : (
        <div className="grid gap-3 md:grid-cols-2">
          <Field label={labels[2]}>
            <Input value={id} onChange={(e) => setId(e.target.value)} />
          </Field>
          <Field label={labels[3]}>
            <Input type="file" accept=".json" onChange={(e) => setFile(e.target.files?.[0])} />
          </Field>
        </div>
      )}
      <Button variant="outline" disabled={!connected && (!id.trim() || !file)} onClick={() => void save()}>
        {connected ? labels[1] : labels[0]}
      </Button>
    </fieldset>
  );
}
