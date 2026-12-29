import { AlertCircle, ArrowRight, CheckCircle2, ChevronDown } from "lucide-react";

import { Button } from "@/components/ui/button";
import { BusinessOverview } from "./business-overview";
import type { InboxTarget } from "@/features/inbox/queues";
import { ProviderStatusCard } from "@/features/dashboard/provider-status-card";
import { SessionTable } from "@/features/logs/session-table";
import { formatMessage, translateStatus, useI18n } from "@/lib/i18n";
import { isRuntimeRunning } from "@/lib/runtime";
import type {
  ActiveSession,
  BackendHealth,
  FollowUpTask,
  ProviderInfo,
  ReadinessCheck,
  RuntimeStatus,
  SessionRecord,
} from "@/lib/types";
import { cn } from "@/lib/utils";

function translateReadinessLabel(id: string, fallback: string, t: (key: string, fallback?: string) => string) {
  const keyById: Record<string, string> = {
    agent: "agent.title",
    backend: "common.backend",
    business: "business.title",
    business_hours: "businessHours.title",
    phone: "phone.title",
    provider: "common.provider",
    runtime: "common.runtime",
    tools: "common.tools",
  };

  return t(keyById[id] ?? "", fallback);
}

export function DashboardView({
  tasks,
  tasksAvailable,
  onOpenInbox,
  onOpenAnalytics,
  onOpenLogs,
  status,
  backendHealth,
  activeSession,
  providers,
  sessions,
  readinessChecks,
}: {
  tasks: FollowUpTask[];
  tasksAvailable: boolean;
  onOpenInbox: (target: InboxTarget) => void;
  onOpenAnalytics: () => void;
  onOpenLogs: () => void;
  status: RuntimeStatus;
  backendHealth: BackendHealth;
  activeSession?: ActiveSession;
  providers: ProviderInfo[];
  sessions: SessionRecord[];
  readinessChecks: ReadinessCheck[];
}) {
  const { t } = useI18n();
  const readyCount = readinessChecks.filter((check) => check.ready).length;
  const runtimeRunning = isRuntimeRunning(status.background_status);
  const runtimeLabel = translateStatus(status.background_status, t);

  const missing = readinessChecks.filter((check) => !check.ready);

  return (
    <div className="min-w-0 space-y-6">
      {status.last_error && (
        <div role="alert" className="flex gap-3 rounded-lg bg-destructive/10 p-4 text-sm text-destructive">
          <AlertCircle className="mt-0.5 size-4 shrink-0" />
          <div className="min-w-0 break-words">
            <p className="font-medium">{t("dashboard.runtimeDegraded")}</p>
            {status.last_error}
          </div>
        </div>
      )}
      <BusinessOverview
        online={backendHealth.available}
        tasks={tasks}
        tasksAvailable={tasksAvailable}
        onOpenInbox={onOpenInbox}
        onOpenAnalytics={onOpenAnalytics}
      />

      <details className="group border-y">
        <summary className="flex cursor-pointer list-none items-center gap-3 py-4 text-sm [&::-webkit-details-marker]:hidden">
          {missing.length ? (
            <AlertCircle className="size-4 shrink-0 text-amber-600 dark:text-amber-400" />
          ) : (
            <CheckCircle2 className="size-4 shrink-0" />
          )}
          <span className="flex min-w-0 flex-1 flex-wrap items-center gap-x-3 gap-y-1">
            <span className="font-medium">
              {t("dashboard.checks")} · {readyCount}/{readinessChecks.length}
            </span>
            <span className="text-muted-foreground">
              {missing.length
                ? missing.map((check) => translateReadinessLabel(check.id, check.label, t)).join(", ")
                : t("status.ready")}
            </span>
          </span>
          <ChevronDown className="size-4 shrink-0 transition-transform group-open:rotate-180" />
        </summary>
        <div className="space-y-4 pb-5">
          <div className="flex flex-wrap gap-x-6 gap-y-1 text-sm text-muted-foreground">
            <span>
              {t("common.runtime")}: <span className={cn(runtimeRunning && "shimmer-text")}>{runtimeLabel}</span>
            </span>
            <span>
              {t("common.session")}: {translateStatus(activeSession?.status || "idle", t)}
            </span>
            <span>
              {t("common.limit")}:{" "}
              {formatMessage(t("common.minutes"), { count: status.session_limit_seconds / 60 })}
            </span>
          </div>
          <div className="grid gap-3 lg:grid-cols-2">
            {providers.map((provider) => (
              <ProviderStatusCard key={provider.name} provider={provider} />
            ))}
          </div>
          <div className="grid gap-4 lg:grid-cols-2 xl:grid-cols-3">
            {readinessChecks.map((check) => {
              const Icon = check.ready ? CheckCircle2 : AlertCircle;
              return (
                <div key={check.id} className="flex gap-2 text-sm">
                  <Icon className="mt-0.5 size-4 shrink-0" />
                  <div className="min-w-0 break-words">
                    <p className="font-medium">{translateReadinessLabel(check.id, check.label, t)}</p>
                    <p className="text-muted-foreground">{check.detail}</p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </details>
      <section className="space-y-3">
        <div className="flex items-center justify-between gap-2">
          <h2 className="font-display text-lg font-semibold">{t("dashboard.recentSessions")}</h2>
          <Button size="sm" variant="ghost" onClick={onOpenLogs}>
            {t("nav.logs")}
            <ArrowRight />
          </Button>
        </div>
        <SessionTable sessions={sessions.slice(0, 6)} />
      </section>
    </div>
  );
}
