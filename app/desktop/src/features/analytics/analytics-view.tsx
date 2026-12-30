import {
  BarChart3,
  CalendarClock,
  CheckCircle2,
  Clock3,
  Inbox,
  PhoneCall,
  PhoneOff,
  RefreshCw,
  Wrench,
} from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { api } from "@/lib/api";
import { formatMessage, translateStatus, useI18n } from "@/lib/i18n";
import type { LocalAnalytics, LogTimeWindow } from "@/lib/types";
import { CallCharts } from "./call-charts";

function formatDuration(seconds: number) {
  if (seconds <= 0) {
    return "0s";
  }
  const minutes = Math.floor(seconds / 60);
  const remaining = seconds % 60;
  if (minutes <= 0) {
    return `${remaining}s`;
  }
  return `${minutes}m ${remaining.toString().padStart(2, "0")}s`;
}

function recordRows(record: Record<string, number>) {
  return Object.entries(record)
    .filter(([, value]) => value > 0)
    .sort((first, second) => second[1] - first[1] || first[0].localeCompare(second[0]));
}

function taskTypeLabel(type: string, t: (key: string, fallback?: string) => string) {
  return t(`analytics.task.${type}`, type.split("_").join(" "));
}

function toolLabel(tool: string, t: (key: string, fallback?: string) => string) {
  return t(`analytics.tool.${tool}`, tool.split("_").join(" "));
}

function outcomeTone(outcome: string): "green" | "red" | "yellow" | "neutral" {
  if (["agent_hung_up", "caller_hung_up", "completed", "transferred"].includes(outcome)) {
    return "green";
  }
  if (["backend_shutdown", "failed", "network_error", "provider_error", "unknown"].includes(outcome)) {
    return "red";
  }
  if (["active", "timeout", "timeout_5_minutes", "transferring"].includes(outcome)) {
    return "yellow";
  }
  return "neutral";
}

export default function AnalyticsView({ online }: { online: boolean }) {
  const { t } = useI18n();
  const [range, setRange] = useState<LogTimeWindow>("24h");
  const [refresh, setRefresh] = useState(0);
  const [report, setReport] = useState<LocalAnalytics | null>();
  const [loading, setLoading] = useState(false);
  useEffect(() => {
    if (!online) return;
    let active = true;
    let timer: number;
    async function load() {
      setLoading(true);
      const result = await api.analytics(range).catch(() => null);
      if (!active) return;
      setReport(result?.analytics.previous ? result.analytics : null);
      setLoading(false);
      timer = window.setTimeout(load, 60000);
    }
    void load();
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [online, range, refresh]);

  return (
    <div className="flex min-w-0 flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-display text-lg font-semibold">{t("analytics.overview")}</h2>
          <p className="mt-1 text-xs text-muted-foreground">
            {t("analytics.compare")} · {report?.timezone || Intl.DateTimeFormat().resolvedOptions().timeZone}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="ghost"
            size="icon"
            aria-label={t("action.refresh")}
            title={t("action.refresh")}
            disabled={!online || loading}
            onClick={() => setRefresh((n) => n + 1)}
          >
            <RefreshCw className={online && loading ? "animate-spin" : ""} />
          </Button>
          <Tabs
            value={range}
            onValueChange={(value) => {
              setReport(undefined);
              setRange(value as LogTimeWindow);
            }}
          >
            <TabsList className="h-9 rounded-full" aria-label={t("logs.timeRange")}>
              {["24h", "7d", "30d"].map((key) => (
                <TabsTrigger key={key} className="rounded-full py-1" value={key} title={t(`logs.window.${key}`)}>
                  {t(`analytics.range.${key}`)}
                </TabsTrigger>
              ))}
            </TabsList>
          </Tabs>
        </div>
      </div>
      {!online || !report ? (
        <p role="status" className="py-10 text-center text-sm text-muted-foreground">
          {t(!online ? "analytics.unavailable" : report === null ? "analytics.loadError" : "common.loading")}
        </p>
      ) : (
        <Report analytics={report} />
      )}
    </div>
  );
}

function Report({ analytics }: { analytics: LocalAnalytics }) {
  const { t } = useI18n();
  const { calls, bookings, previous } = analytics;
  return (
    <>
      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        <Comparison
          icon={<PhoneCall />}
          label={t("analytics.totalCalls")}
          value={calls.total}
          prior={previous.calls.total}
        />
        <Comparison
          icon={<CheckCircle2 />}
          label={t("analytics.answeredCalls")}
          value={calls.answered}
          prior={previous.calls.answered}
        />
        <Comparison
          icon={<Clock3 />}
          label={t("analytics.averageDuration")}
          value={calls.average_duration_seconds}
          prior={previous.calls.average_duration_seconds}
          kind="duration"
        />
        <Comparison
          icon={<CalendarClock />}
          label={t("analytics.conversion")}
          value={bookings.conversion_rate}
          prior={previous.bookings.conversion_rate}
          kind="rate"
        />
      </div>
      <CallCharts report={analytics} />
      <section className="space-y-3">
        <h3 className="text-base font-medium">{t("analytics.conversion")}</h3>
        <div className="grid gap-x-8 gap-y-3 lg:grid-cols-2">
          {[analytics, previous].map((period, index) => (
            <div className="space-y-2" key={period.since}>
              <div className="flex flex-wrap justify-between gap-2 text-sm">
                <span className="text-muted-foreground">{t(index ? "analytics.previous" : "analytics.current")}</span>
                <span className="tabular-nums">
                  {formatMessage(t("analytics.confirmedOf"), {
                    confirmed: period.bookings.confirmed,
                    total: period.bookings.requests,
                  })}
                </span>
              </div>
              <div className="h-2 overflow-hidden rounded-full bg-muted">
                <div
                  className={index ? "h-full bg-muted-foreground" : "h-full bg-foreground"}
                  style={{ width: (period.bookings.conversion_rate ?? 0) + "%" }}
                />
              </div>
            </div>
          ))}
        </div>
        <p className="text-xs text-muted-foreground">{t("analytics.definition")}</p>
      </section>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-3 xl:grid-cols-4">
        <MetricCard
          icon={<PhoneOff />}
          label={t("analytics.needsAttention")}
          value={calls.failed_or_error}
          tone={calls.failed_or_error > 0 ? "red" : "neutral"}
        />
        <MetricCard icon={<Inbox />} label={t("analytics.callbacks")} value={analytics.highlights.callbacks} />
        <MetricCard
          icon={<Inbox />}
          label={t("analytics.customerRequests")}
          value={analytics.highlights.customer_requests}
        />
        <MetricCard
          icon={<Inbox />}
          label={t("analytics.unresolvedQuestions")}
          value={analytics.highlights.unresolved_questions}
        />
        <MetricCard
          icon={<BarChart3 />}
          label={t("analytics.transferRequests")}
          value={analytics.highlights.transfer_requests}
        />
        <MetricCard
          icon={<PhoneOff />}
          label={t("analytics.transferFailed")}
          value={analytics.highlights.transfer_failures}
        />
        <MetricCard
          icon={<Wrench />}
          label={t("analytics.providerFailures")}
          value={analytics.highlights.provider_failures}
          tone={analytics.highlights.provider_failures > 0 ? "red" : "neutral"}
        />
        <MetricCard icon={<Inbox />} label={t("analytics.openTasks")} value={analytics.tasks.open} />
      </div>
      <div className="grid gap-6 xl:grid-cols-3">
        <BreakdownTable
          title={t("analytics.callOutcomes")}
          description={t("analytics.callOutcomesDescription")}
          empty={t("analytics.noCallOutcomes")}
          rows={recordRows(analytics.calls.by_outcome)}
          labelFor={(key) => translateStatus(key, t)}
          badgeFor={(key) => <Badge tone={outcomeTone(key)}>{translateStatus(key, t)}</Badge>}
        />
        <BreakdownTable
          title={t("analytics.taskBreakdown")}
          description={t("analytics.taskBreakdownDescription")}
          empty={t("analytics.noTasks")}
          rows={recordRows(analytics.tasks.by_type)}
          labelFor={(key) => taskTypeLabel(key, t)}
        />
        <BreakdownTable
          title={t("analytics.toolUsage")}
          description={t("analytics.toolUsageDescription")}
          empty={t("analytics.noTools")}
          rows={recordRows(analytics.tools.by_tool)}
          labelFor={(key) => toolLabel(key, t)}
        />
      </div>
    </>
  );
}

function Comparison({
  icon,
  label,
  value,
  prior,
  kind,
}: {
  icon: ReactNode;
  label: string;
  value: number | null;
  prior: number | null;
  kind?: "duration" | "rate";
}) {
  const { t } = useI18n();
  function format(n: number | null) {
    if (n === null) return "—";
    if (kind === "duration") return formatDuration(n);
    return kind === "rate" ? n + "%" : String(n);
  }
  const diff = value === null || prior === null ? null : Math.round((value - prior) * 10) / 10;
  return (
    <div className="min-w-0 space-y-2 rounded-lg bg-muted/40 p-4">
      <p className="flex items-center gap-2 text-sm font-medium [&_svg]:size-4 [&_svg]:shrink-0 [&_svg]:text-muted-foreground">
        {icon}
        {label}
      </p>
      <div className="flex flex-wrap items-center gap-x-2 gap-y-1 tabular-nums">
        <span className="font-display text-xl font-semibold">{format(value)}</span>
        {diff !== null && (
          <span className="text-xs text-muted-foreground">
            {diff === 0
              ? t("analytics.unchanged")
              : (diff > 0 ? "+" : "−") +
                (kind === "rate"
                  ? formatMessage(t("analytics.points"), { value: Math.abs(diff) })
                  : format(Math.abs(diff)))}
          </span>
        )}
      </div>
      <p className="text-xs tabular-nums text-muted-foreground">
        {t("analytics.previous")} · {format(prior)}
      </p>
    </div>
  );
}

function MetricCard({
  icon,
  label,
  value,
  tone = "neutral",
}: {
  icon: ReactNode;
  label: string;
  value: ReactNode;
  tone?: "neutral" | "red";
}) {
  return (
    <div className="flex gap-3 rounded-lg bg-muted/40 p-4">
      <div
        className={
          tone === "red"
            ? "mt-0.5 shrink-0 text-destructive [&_svg]:h-4 [&_svg]:w-4"
            : "mt-0.5 shrink-0 text-muted-foreground [&_svg]:h-4 [&_svg]:w-4"
        }
      >
        {icon}
      </div>
      <div className="min-w-0">
        <p className="text-sm font-medium">{label}</p>
        <p className={tone === "red" ? "text-sm text-destructive" : "text-sm text-muted-foreground"}>{value}</p>
      </div>
    </div>
  );
}

function BreakdownTable({
  title,
  description,
  empty,
  rows,
  labelFor,
  badgeFor,
}: {
  title: string;
  description: string;
  empty: string;
  rows: Array<[string, number]>;
  labelFor: (key: string) => string;
  badgeFor?: (key: string) => ReactNode;
}) {
  const { t } = useI18n();

  return (
    <section className="min-w-0 space-y-3 border-t border-border pt-4">
      <div>
        <h3 className="text-base font-medium">{title}</h3>
        <p className="text-sm text-muted-foreground">{description}</p>
      </div>
      {rows.length === 0 ? (
        <div className="rounded-lg bg-muted/40 p-4 text-sm text-muted-foreground">{empty}</div>
      ) : (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>{t("common.type")}</TableHead>
              <TableHead className="text-right">{t("common.count")}</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {rows.map(([key, value]) => (
              <TableRow key={key}>
                <TableCell>{badgeFor ? badgeFor(key) : labelFor(key)}</TableCell>
                <TableCell className="text-right">{value}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </section>
  );
}
