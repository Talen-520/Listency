import { useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, ChevronRight, History, Play, RotateCcw } from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { formatDate } from "@/lib/format";
import { formatMessage, translateStatus, useI18n } from "@/lib/i18n";
import type { EvaluationRun, EvaluationScenario, EvaluationScenarioResult } from "@/lib/types";

function duration(ms: number) {
  return ms < 1000 ? `${ms} ms` : `${(ms / 1000).toFixed(1)} s`;
}

function ResultDetail({ result }: { result: EvaluationScenarioResult }) {
  const { t } = useI18n();
  return (
    <div className="min-w-0 space-y-2 pb-4 pl-6 text-sm">
      {result.errors.map((error, i) => (
        <p className="break-words text-destructive" key={i}>
          {error}
        </p>
      ))}
      {result.tool_calls && (
        <p>
          <span className="text-muted-foreground">{t("nav.tools")}: </span>
          {result.tool_calls.map((tool) => t(`analytics.tool.${tool}`, tool)).join(" → ") || t("evaluations.none")}
        </p>
      )}
      {result.task_types && (
        <p>
          <span className="text-muted-foreground">{t("nav.inbox")}: </span>
          {result.task_types.map((type) => t(`analytics.task.${type}`, type)).join(", ") || t("evaluations.none")}
        </p>
      )}
      <details>
        <summary className="cursor-pointer text-xs text-muted-foreground">{t("evaluations.technical")}</summary>
        <pre className="mt-2 max-h-48 overflow-auto rounded-md bg-muted/50 p-3 text-xs">
          {JSON.stringify(result.actual, null, 2)}
        </pre>
      </details>
    </div>
  );
}

export function EvaluationsView({
  evaluationRunning,
  runs,
  scenarios,
  selectedRun,
  onInspectRun,
  onRunEvaluations,
}: {
  evaluationRunning: boolean;
  runs: EvaluationRun[];
  scenarios: EvaluationScenario[];
  selectedRun: EvaluationRun | null;
  onInspectRun: (id: string) => Promise<void>;
  onRunEvaluations: (ids: string[]) => void;
}) {
  const { t } = useI18n();
  const [excluded, setExcluded] = useState<string[]>([]);
  const [expanded, setExpanded] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const latestId = runs[0]?.id;
  const selected = scenarios.filter(({ id }) => !excluded.includes(id)).map(({ id }) => id);
  const results = selectedRun?.results ?? [];
  const failed = scenarios.filter(({ id }) => results.some((r) => r.id === id && r.status === "failed"));
  const disabled = evaluationRunning || loading;
  const all = selected.length === scenarios.length;

  useEffect(() => {
    if (!selectedRun && latestId) {
      setLoading(true);
      void onInspectRun(latestId)
        .catch((error) => toast.error(error.message))
        .finally(() => setLoading(false));
    }
  }, [latestId, selectedRun, onInspectRun]);

  useEffect(() => {
    setExpanded((selectedRun?.results ?? []).filter((result) => result.status === "failed").map((result) => result.id));
  }, [selectedRun]);

  const summary = (run: EvaluationRun) =>
    formatMessage(t("evaluations.passFail"), {
      passed: run.passed_count,
      failed: run.failed_count,
    });

  return (
    <section className="min-w-0 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="max-w-xl">
          <h2 className="font-display text-lg font-semibold">{t("evaluations.local")}</h2>
          <p className="mt-1 text-sm text-muted-foreground">{t("evaluations.scope")}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          {failed.length > 0 && (
            <Button variant="outline" disabled={disabled} onClick={() => onRunEvaluations(failed.map(({ id }) => id))}>
              <RotateCcw />
              {t("evaluations.rerunFailed")} ({failed.length})
            </Button>
          )}
          <Button disabled={disabled || !selected.length} onClick={() => onRunEvaluations(selected)}>
            <Play className="fill-current" />
            {evaluationRunning ? t("evaluations.running") : t(all ? "evaluations.runAll" : "evaluations.runSelected")}
            {!evaluationRunning && ` (${selected.length})`}
          </Button>
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-3 border-y border-border py-4">
        <div className="flex min-w-0 items-center gap-2">
          <History className="size-4 shrink-0 text-muted-foreground" />
          <Select
            value={selectedRun?.id ?? ""}
            disabled={disabled || !runs.length}
            onValueChange={async (id) => {
              setLoading(true);
              try {
                await onInspectRun(id);
              } catch (error) {
                toast.error(error instanceof Error ? error.message : t("toast.actionFailed"));
              } finally {
                setLoading(false);
              }
            }}
          >
            <SelectTrigger className="w-56 max-w-full" aria-label={t("evaluations.recentRuns")}>
              <SelectValue
                placeholder={t(
                  loading ? "common.loading" : runs.length ? "evaluations.recentRuns" : "evaluations.noRunsShort",
                )}
              >
                {selectedRun ? formatDate(selectedRun.created_at) : undefined}
              </SelectValue>
            </SelectTrigger>
            <SelectContent>
              {runs.map((run) => (
                <SelectItem key={run.id} value={run.id} textValue={formatDate(run.created_at)}>
                  <span className="block">{formatDate(run.created_at)}</span>
                  <span className="block text-xs text-muted-foreground">{summary(run)}</span>
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        {selectedRun && (
          <div aria-live="polite" className="flex flex-wrap items-center gap-3 text-sm">
            <Badge tone={selectedRun.failed_count ? "red" : "green"}>{summary(selectedRun)}</Badge>
            <span className="text-xs text-muted-foreground">{duration(selectedRun.duration_ms)}</span>
          </div>
        )}
      </div>
      <div>
        <label className="flex w-fit cursor-pointer items-center gap-3 pb-3 text-sm font-medium">
          <input
            type="checkbox"
            className="size-4 accent-foreground dark:[color-scheme:dark]"
            disabled={disabled || !scenarios.length}
            checked={all && !!scenarios.length}
            ref={(node) => {
              if (node) node.indeterminate = !all && !!selected.length;
            }}
            onChange={(e) => setExcluded(e.target.checked ? [] : scenarios.map(({ id }) => id))}
          />
          {t("evaluations.selectAll")} ({selected.length}/{scenarios.length})
        </label>
        {!scenarios.length && <p className="text-sm text-muted-foreground">{t("evaluations.noScenarios")}</p>}
        <div className="divide-y divide-border border-y border-border">
          {scenarios.map((scenario) => {
            const { id } = scenario;
            const name = t(`evaluations.name.${id}`, scenario.title);
            const result = results.find((item) => item.id === id);
            const open = expanded.includes(id);
            const passed = result?.status === "passed";
            const Icon = passed ? CheckCircle2 : AlertCircle;
            return (
              <div key={id}>
                <div className="flex flex-wrap items-center gap-3 py-3">
                  <label className="flex min-w-0 flex-[1_1_18rem] cursor-pointer items-start gap-3">
                    <input
                      type="checkbox"
                      aria-label={name}
                      checked={selected.includes(id)}
                      disabled={disabled}
                      className="mt-0.5 size-4 shrink-0 accent-foreground dark:[color-scheme:dark]"
                      onChange={(e) =>
                        setExcluded(e.target.checked ? excluded.filter((key) => key !== id) : [...excluded, id])
                      }
                    />
                    <span className="min-w-0 text-sm">
                      <span className="block font-medium">{name}</span>
                      <span className="block text-muted-foreground">
                        {t(`evaluations.expect.${id}`, scenario.description)}
                      </span>
                    </span>
                  </label>
                  {result ? (
                    <button
                      type="button"
                      aria-expanded={open}
                      aria-label={`${t("evaluations.runDetail")}: ${name}`}
                      className="ml-auto flex items-center gap-2 rounded-md px-2 py-1.5 text-xs hover:bg-muted"
                      onClick={() => setExpanded(open ? expanded.filter((key) => key !== id) : [...expanded, id])}
                    >
                      <span className="text-muted-foreground">{duration(result.duration_ms)}</span>
                      <Icon
                        className={passed ? "size-4 text-emerald-600 dark:text-emerald-400" : "size-4 text-destructive"}
                      />
                      {translateStatus(result.status, t)}
                      <ChevronRight className={open ? "size-4 rotate-90" : "size-4"} />
                    </button>
                  ) : (
                    <span className="ml-auto px-2 text-xs text-muted-foreground">{t("evaluations.notRun")}</span>
                  )}
                </div>
                {result && open && <ResultDetail result={result} />}
              </div>
            );
          })}
          {results
            .filter((result) => !scenarios.some(({ id }) => id === result.id))
            .map((result) => (
              <details key={result.id} className="py-3 text-sm">
                <summary className="cursor-pointer">
                  {result.title} · {translateStatus(result.status, t)}
                </summary>
                <ResultDetail result={result} />
              </details>
            ))}
        </div>
      </div>
    </section>
  );
}
