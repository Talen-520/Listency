import { useEffect, useState } from "react";
import {
  ArrowRight,
  CalendarClock,
  ChevronRight,
  Inbox,
  PhoneIncoming,
  PhoneOutgoing,
  PhoneCall,
  Headphones,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { inQueue, type InboxTarget } from "@/features/inbox/queues";
import { api } from "@/lib/api";
import { businessDateFormat } from "@/lib/format";
import { formatMessage, useI18n } from "@/lib/i18n";
import type { DailyCalls, FollowUpTask } from "@/lib/types";
import { cn } from "@/lib/utils";

function useDailyCalls(online: boolean) {
  const [calls, setCalls] = useState<DailyCalls | null>();
  useEffect(() => {
    if (!online) {
      setCalls(null);
      return;
    }
    let disposed = false;
    let timer: number;
    async function refresh() {
      const data = await api.dailyCalls().catch(() => null);
      if (!disposed) {
        setCalls(data);
        timer = window.setTimeout(refresh, 10_000);
      }
    }
    void refresh();
    return () => {
      disposed = true;
      window.clearTimeout(timer);
    };
  }, [online]);
  return online ? calls : null;
}

function CallChart({ calls }: { calls?: DailyCalls | null }) {
  const { t } = useI18n();
  if (!calls?.total) {
    return (
      <div className="flex min-h-40 flex-col items-center justify-center gap-3 text-sm text-muted-foreground">
        <PhoneIncoming className="size-5" />
        {t(
          calls === undefined ? "common.loading" : calls === null ? "dashboard.unavailable" : "dashboard.noCalls",
        )}
      </div>
    );
  }
  const peak = Math.max(...calls.hourly);
  return (
    <figure className="space-y-3 pt-4">
      <figcaption className="text-sm text-muted-foreground">
        {formatMessage(t("dashboard.answered"), { answered: calls.answered, total: calls.total })}
      </figcaption>
      <div className="flex h-32 items-end gap-1 border-b">
        {calls.hourly.map((count, hour) => {
          const label = formatMessage(t("dashboard.hourCount"), { hour, count });
          return (
            <div
              key={hour}
              className="group relative flex h-full min-w-0 flex-1 items-end"
              tabIndex={count ? 0 : undefined}
              role="img"
              aria-label={label}
            >
              <span
                className={cn("w-full rounded-t-sm", count ? "bg-foreground/80" : "bg-muted")}
                style={{ height: count ? `max(4px, ${(count / peak) * 90}%)` : 3 }}
              />
              <span
                className={cn(
                  "pointer-events-none absolute bottom-full z-10 hidden whitespace-nowrap rounded-md bg-foreground px-2 py-1 text-xs text-background group-hover:block group-focus:block",
                  hour < 12 ? "left-0" : "right-0",
                )}
              >
                {label}
              </span>
            </div>
          );
        })}
      </div>
      <div aria-hidden className="grid grid-cols-6 text-xs tabular-nums text-muted-foreground">
        {["00", "04", "08", "12", "16", "20"].map((time) => (
          <span key={time}>{time}:00</span>
        ))}
      </div>
    </figure>
  );
}

export function BusinessOverview({
  online,
  tasks,
  tasksAvailable,
  onOpenAnalytics,
  onOpenInbox,
}: {
  online: boolean;
  tasks: FollowUpTask[];
  tasksAvailable: boolean;
  onOpenAnalytics: () => void;
  onOpenInbox: (target: InboxTarget) => void;
}) {
  const { t, language } = useI18n();
  const calls = useDailyCalls(online);
  const available = online && tasksAvailable;
  const open = tasks
    .filter((task) => inQueue(task, "requests"))
    .sort((a, b) => b.created_at.localeCompare(a.created_at) || b.id - a.id);
  const timeZone = calls?.timezone || undefined;
  const date = businessDateFormat(language, timeZone, { month: "short", day: "numeric", weekday: "short" });
  const timestamp = businessDateFormat(language, timeZone, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
  const metrics = [
    { key: "calls", icon: PhoneIncoming, value: calls?.total },
    {
      key: "rate",
      icon: Headphones,
      value: calls?.total ? `${Math.round((100 * calls.answered) / calls.total)}%` : undefined,
    },
    {
      key: "pendingBookings",
      icon: CalendarClock,
      value: available ? open.filter((task) => inQueue(task, "pendingBookings")).length : undefined,
    },
    {
      key: "pendingCallbacks",
      icon: PhoneOutgoing,
      value: available ? open.filter((task) => inQueue(task, "pendingCallbacks")).length : undefined,
    },
  ] as const;

  return (
    <div className="space-y-6">
      <section className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
            <h2 className="font-display text-lg font-semibold">{t("dashboard.today")}</h2>
            {calls && (
              <span className="text-sm text-muted-foreground">
                {date.format(new Date(calls.generated_at))} · {date.resolvedOptions().timeZone}
              </span>
            )}
          </div>
          <Button size="sm" variant="ghost" onClick={onOpenAnalytics}>
            {t("nav.analytics")}
            <ArrowRight />
          </Button>
        </div>
        <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
          {metrics.map(({ key, value, icon: Icon }) => {
            const queue = key === "pendingBookings" || key === "pendingCallbacks" ? key : null;
            const Tag = queue ? "button" : "div";
            return (
              <Tag
                key={key}
                className={cn(
                  "flex min-w-0 flex-col justify-between gap-3 rounded-lg bg-muted/50 p-4 text-left",
                  queue && "transition-colors hover:bg-muted focus-visible:ring-2 focus-visible:ring-ring",
                )}
                onClick={queue ? () => onOpenInbox({ queue }) : undefined}
              >
                <span className="flex items-center gap-2 text-sm font-medium">
                  <Icon className="size-4 shrink-0 text-muted-foreground" />
                  {t(`dashboard.${key}`)}
                </span>
                <span className="flex w-full items-center justify-between font-display text-2xl font-semibold tabular-nums">
                  {value ?? "–"}
                  {queue && <ChevronRight className="size-4 text-muted-foreground" />}
                </span>
              </Tag>
            );
          })}
        </div>
      </section>

      <div className="grid min-w-0 gap-6 xl:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
        <section className="min-w-0">
          <div className="flex min-h-10 items-center justify-between gap-2 border-b pb-2">
            <h2 className="font-display text-lg font-semibold">{t("dashboard.recent")}</h2>
            <Button size="sm" variant="ghost" onClick={() => onOpenInbox({ queue: "requests" })}>
              {t("dashboard.recentLabel")}
              <ArrowRight />
            </Button>
          </div>
          {!available || !open.length ? (
            <div className="flex min-h-40 flex-col items-center justify-center gap-3 text-sm text-muted-foreground">
              <Inbox className="size-5" />
              {t(available ? "inbox.emptyOpen" : "dashboard.unavailable")}
            </div>
          ) : (
            <ul className="divide-y">
              {open.slice(0, 5).map((task) => {
                const Icon =
                  task.type === "booking_request" ? CalendarClock : task.type === "callback" ? PhoneCall : Inbox;
                return (
                  <li key={task.id}>
                    <button
                      className="flex w-full items-center gap-3 py-3 text-left text-sm transition-colors hover:bg-muted/50"
                      onClick={() => onOpenInbox({ queue: "requests", taskId: task.id })}
                    >
                      <Icon className="size-4 shrink-0 text-muted-foreground" />
                      <span className="min-w-0 flex-1">
                        <span className="block truncate font-medium">
                          {task.caller_name || task.caller_phone || t("inbox.guest")}
                        </span>
                        <span className="block truncate text-muted-foreground">
                          {t(`analytics.task.${task.type}`, task.title)} · {task.source_event === "missed_call" ? t("notifications.missedSummary") : task.summary}
                        </span>
                      </span>
                      <span className="flex shrink-0 flex-col items-end gap-1">
                        <Badge tone={task.priority === "high" ? "red" : "neutral"}>
                          {t(
                            task.priority === "high"
                              ? "dashboard.urgent"
                              : task.status === "new"
                                ? "dashboard.fresh"
                                : "inbox.inProgress",
                          )}
                        </Badge>
                        <time className="text-xs text-muted-foreground" dateTime={task.created_at}>
                          {timestamp.format(new Date(task.created_at))}
                        </time>
                      </span>
                      <ChevronRight className="size-4 shrink-0 text-muted-foreground" />
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </section>
        <section className="min-w-0">
          <h2 className="flex min-h-10 items-center border-b pb-2 font-display text-lg font-semibold">
            {t("dashboard.hourly")}
          </h2>
          <CallChart calls={calls} />
        </section>
      </div>
    </div>
  );
}
