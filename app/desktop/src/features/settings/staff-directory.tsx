import { useEffect, useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Field } from "@/components/field";
import { api, type Staff } from "@/lib/api";
import { useI18n } from "@/lib/i18n";

const labels = {
  en: [
    "Staff directory",
    "Name",
    "Department",
    "Phone",
    "From",
    "Until",
    "Add staff",
    "Save directory",
    "Use unique names and international numbers.",
    "Daily hours in business time. Equal times mean all day.",
  ],
  zh: [
    "员工通讯录",
    "姓名",
    "部门",
    "电话",
    "上班",
    "下班",
    "添加员工",
    "保存通讯录",
    "姓名不能重复，电话号码需包含国际区号。",
    "每日值班时间采用商家时区，起止时间相同表示全天。",
  ],
  ja: [
    "スタッフ一覧",
    "名前",
    "部署",
    "電話",
    "開始",
    "終了",
    "追加",
    "一覧を保存",
    "名前の重複を避け、国番号を入力してください。",
    "店舗の現地時間。開始と終了が同じ場合は終日。",
  ],
};

export function StaffDirectory() {
  const { language, t } = useI18n();
  const l = labels[language];
  const [staff, setStaff] = useState<Staff[]>();
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);
  function loadDirectory() {
    setFailed(false);
    void api.staff().then(setStaff).catch(() => setFailed(true));
  }
  useEffect(loadDirectory, []);
  if (!staff) {
    return (
      <div className="space-y-3">
        <h2 className="text-lg font-semibold">{l[0]}</h2>
        <p role="status" className="text-sm text-muted-foreground">
          {t(failed ? "backend.unavailable" : "common.loading")}
        </p>
        {failed && <Button variant="outline" onClick={loadDirectory}>{t("action.refresh")}</Button>}
      </div>
    );
  }
  async function save(rows: Staff[]) {
    const names = new Set(rows.map((row) => row.name.trim().toLowerCase()));
    if (
      names.size !== rows.length ||
      rows.some((row) => !row.name.trim() || !/^\+[1-9]\d{6,14}$/.test(row.phone.trim()) || !row.start || !row.end)
    ) {
      toast.error(l[8]);
      return;
    }
    setBusy(true);
    try {
      setStaff(await api.saveStaff(rows));
      toast.success(l[0] + " ✓");
    } catch (error) {
      toast.error(String(error));
    } finally {
      setBusy(false);
    }
  }
  return (
    <fieldset disabled={busy} className="min-w-0 space-y-3">
      <legend className="text-lg font-semibold">{l[0]}</legend>
      <p className="text-sm text-muted-foreground">{l[9]}</p>
      {staff.map((person, i) => (
        <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-[1fr_1fr_1.2fr_auto_auto_auto] items-end" key={i}>
          {(["name", "department", "phone", "start", "end"] as const).map((key, j) => (
            <Field label={l[j + 1]} key={key}>
              <Input
                type={j >= 3 ? "time" : j === 2 ? "tel" : "text"}
                value={person[key]}
                placeholder={j === 2 ? "+15551234567" : undefined}
                onChange={(e) => setStaff(staff.map((p, k) => (i === k ? { ...p, [key]: e.target.value } : p)))}
              />
            </Field>
          ))}
          <Button
            size="icon"
            variant="ghost"
            title={t("action.delete")}
            aria-label={t("action.delete")}
            onClick={() => setStaff(staff.filter((_, k) => k !== i))}
          >
            <Trash2 />
          </Button>
        </div>
      ))}
      <div className="flex gap-2 flex-wrap">
        <Button
          variant="outline"
          onClick={() =>
            setStaff([...staff, { name: "", department: "", phone: "", start: "09:00", end: "17:00" }])
          }
        >
          <Plus />
          {l[6]}
        </Button>
        <Button onClick={() => void save(staff)}>{l[7]}</Button>
      </div>
    </fieldset>
  );
}
