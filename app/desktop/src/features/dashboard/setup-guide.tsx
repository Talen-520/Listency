import { useState } from "react";
import { ArrowRight, CheckCircle2, Circle, X } from "lucide-react";
import type { View } from "@/app/navigation";
import { Button } from "@/components/ui/button";
import { useI18n } from "@/lib/i18n";
import { safeGetLocalStorageItem, safeSetLocalStorageItem } from "@/lib/safe-storage";
import type { ReadinessCheck } from "@/lib/types";

const key = "listency.setup.dismissed";
const steps = [
  ["provider", "settings"],
  ["business", "business"],
  ["agent", "agent"],
  ["tools", "tools"],
  ["test", "test"],
  ["phone", "settings"],
] as const;
const labels = {
  en: [
    "First call",
    "Voice provider",
    "Business info",
    "Agent",
    "Tools",
    "Test call",
    "Connect phone",
    "Hide setup",
  ],
  zh: ["首次配置", "语音服务", "商家资料", "助手", "工具", "测试通话", "连接电话", "收起配置"],
  ja: ["初期設定", "音声サービス", "店舗情報", "エージェント", "ツール", "テスト通話", "電話接続", "閉じる"],
};

export function SetupGuide({
  checks,
  tested,
  connected,
  navigate,
}: {
  checks: ReadinessCheck[];
  tested: boolean;
  connected: boolean;
  navigate: (v: View, section?: "providers" | "phone") => void;
}) {
  const { language } = useI18n();
  const l = labels[language];
  const [hidden, setHidden] = useState(() => safeGetLocalStorageItem(key) === "yes");
  const ready = steps.map(([id]) =>
    id === "test" ? tested : id === "phone" ? connected : checks.some((check) => check.id === id && check.ready),
  );
  const next = ready.indexOf(false);
  function toggle() {
    safeSetLocalStorageItem(key, hidden ? "no" : "yes");
    setHidden(!hidden);
  }
  if (hidden || next === -1)
    return next === -1 ? null : (
      <Button size="sm" className="mb-3" variant="outline" onClick={toggle}>
        {l[0]}
      </Button>
    );
  return (
    <section className="mb-4 space-y-3 rounded-lg bg-muted/40 p-4">
      <div className="flex items-center justify-between">
        <h2 className="text-base font-medium">
          {l[0]} · {ready.filter(Boolean).length}/{steps.length}
        </h2>
        <Button variant="ghost" size="icon" title={l[7]} aria-label={l[7]} onClick={toggle}>
          <X />
        </Button>
      </div>
      <div className="flex flex-wrap gap-2">
        {steps.map(([id, view], i) => (
          <Button key={id} variant={next === i ? "default" : "outline"} size="sm"
            onClick={() => navigate(view, id === "provider" ? "providers" : id === "phone" ? "phone" : undefined)}>
            {ready[i] ? <CheckCircle2 /> : next === i ? <ArrowRight /> : <Circle />}
            {l[i + 1]}
          </Button>
        ))}
      </div>
    </section>
  );
}
