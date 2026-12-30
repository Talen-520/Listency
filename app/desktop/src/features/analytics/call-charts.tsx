import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { businessDateFormat } from "@/lib/format";
import { formatMessage, useI18n } from "@/lib/i18n";
import type { AnalyticsPeriod, LocalAnalytics } from "@/lib/types";

const current = "hsl(var(--foreground))";
const previous = "hsl(var(--muted-foreground))";
const hours = (hour: number) => String(hour % 24).padStart(2, "0") + ":00";

export function CallCharts({ report }: { report: LocalAnalytics }) {
  const { t, language } = useI18n();
  const short = businessDateFormat(
    language,
    report.timezone,
    report.window === "24h"
      ? { hour: "2-digit", minute: "2-digit", hourCycle: "h23" }
      : { month: "numeric", day: "numeric" },
  );
  const detailed = businessDateFormat(language, report.timezone, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
    timeZoneName: "short",
  });
  const step = report.window === "24h" ? 3600000 : 86400000;
  const time = (period: AnalyticsPeriod, index: number) => Date.parse(period.since) + index * step;
  const trend = report.trend.map((count, i) => ({
    index: i,
    label: short.format(time(report, i)),
    count,
    prior: report.previous.trend[i],
  }));
  const peak = Math.max(...report.hourly);
  const hourly = report.hourly.map((count, i) => ({
    index: i,
    label: hours(i),
    count,
    prior: report.previous.hourly[i],
  }));
  const busiest = hourly.filter((bin) => bin.count === peak);

  function chart(byHour: boolean) {
    const title = t(byHour ? "analytics.byHour" : "analytics.trend");
    const rows = byHour ? hourly : trend;
    const content = (
      <>
        <CartesianGrid vertical={false} stroke="hsl(var(--border))" strokeDasharray="3 4" />
        <XAxis
          dataKey="index"
          tickFormatter={(i) => rows[i].label}
          axisLine={false}
          tickLine={false}
          minTickGap={18}
          tickMargin={9}
          tick={{ fill: previous, fontSize: 11 }}
        />
        <YAxis
          width={34}
          allowDecimals={false}
          axisLine={false}
          tickLine={false}
          tickCount={5}
          tick={{ fill: previous, fontSize: 11 }}
        />
        <Tooltip
          cursor={{ fill: "hsl(var(--muted) / 0.5)", stroke: previous, strokeDasharray: "3 3" }}
          isAnimationActive={false}
          content={({ active, payload }) => {
            if (!active || !payload?.length) return null;
            const row = rows[payload[0].payload.index];
            if (!row) return null;
            return (
              <div className="max-w-56 rounded-md border bg-background px-3 py-2 text-xs shadow-sm">
                {byHour && (
                  <p className="mb-1 font-medium">
                    {row.label} – {hours(row.index + 1)}
                  </p>
                )}
                {[report, report.previous].map((period, index) => (
                  <div key={period.since} className="py-1">
                    <div className="flex justify-between gap-5">
                      <span>{t(index ? "analytics.previous" : "analytics.current")}</span>
                      <strong>{index ? row.prior : row.count}</strong>
                    </div>
                    {!byHour && (
                      <p className="mt-0.5 text-muted-foreground">
                        {detailed.format(time(period, row.index))} – {detailed.format(time(period, row.index + 1))}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            );
          }}
        />
      </>
    );
    return (
      <figure className="min-w-0 space-y-3" aria-label={title}>
        <figcaption>
          <h3 className="text-base font-medium">{title}</h3>
          <p className="mt-1 min-h-5 text-xs text-muted-foreground">
            {byHour && peak
              ? formatMessage(t("analytics.peak"), {
                  hour: busiest[0].label,
                  end: hours(busiest[0].index + 1),
                  count: peak,
                }) + (busiest.length > 1 ? formatMessage(t("analytics.tied"), { count: busiest.length - 1 }) : "")
              : t(
                  byHour
                    ? "analytics.localHours"
                    : report.window === "24h"
                      ? "analytics.hourBins"
                      : "analytics.dayBins",
                )}
          </p>
        </figcaption>
        <div className="h-52 min-w-0 text-xs tabular-nums">
          {!report.calls.total && !report.previous.calls.total ? (
            <div className="grid h-full place-items-center rounded-md bg-muted/30 text-sm text-muted-foreground">
              {t("analytics.noCallOutcomes")}
            </div>
          ) : (
            <ResponsiveContainer width="100%" height="100%" minWidth={0}>
              {byHour ? (
                <BarChart data={rows} barCategoryGap="12%" barGap={1} margin={{ right: 12, top: 6 }}>
                  {content}
                  <Bar
                    dataKey="count"
                    name={t("analytics.current")}
                    fill={current}
                    radius={[2, 2, 0, 0]}
                    isAnimationActive={false}
                  />
                  <Bar
                    dataKey="prior"
                    name={t("analytics.previous")}
                    fill={previous}
                    fillOpacity={0.55}
                    radius={[2, 2, 0, 0]}
                    isAnimationActive={false}
                  />
                </BarChart>
              ) : (
                <AreaChart data={rows} margin={{ right: 16, top: 6 }}>
                  {content}
                  <Area
                    dataKey="prior"
                    name={t("analytics.previous")}
                    stroke={previous}
                    strokeDasharray="4 4"
                    strokeWidth={1.5}
                    fill="none"
                    isAnimationActive={false}
                  />
                  <Area
                    dataKey="count"
                    name={t("analytics.current")}
                    stroke={current}
                    strokeWidth={2}
                    fill={current}
                    fillOpacity={0.06}
                    dot={{ r: 2, fill: current }}
                    isAnimationActive={false}
                  />
                </AreaChart>
              )}
            </ResponsiveContainer>
          )}
        </div>
      </figure>
    );
  }

  return (
    <section className="space-y-5 border-y border-border py-5">
      <div className="flex flex-wrap gap-x-5 gap-y-1 text-xs text-muted-foreground">
        {[report, report.previous].map((period, i) => (
          <span key={period.since} className="flex items-baseline gap-2">
            <span
              className={
                i ? "size-2 shrink-0 rounded-sm bg-muted-foreground" : "size-2 shrink-0 rounded-sm bg-foreground"
              }
            />
            <span>
              {t(i ? "analytics.previous" : "analytics.current")} · {detailed.format(new Date(period.since))} –{" "}
              {detailed.format(new Date(period.generated_at))}
            </span>
          </span>
        ))}
      </div>
      <div className="grid min-w-0 gap-6 xl:grid-cols-2">
        {chart(false)}
        {chart(true)}
      </div>
    </section>
  );
}
