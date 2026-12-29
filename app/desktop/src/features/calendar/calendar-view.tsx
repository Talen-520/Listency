import { useEffect, useMemo, useRef, useState } from "react";
import FullCalendar from "@fullcalendar/react";
import type { EventApi, EventInput } from "@fullcalendar/core";
import ja from "@fullcalendar/core/locales/ja";
import zh from "@fullcalendar/core/locales/zh-cn";
import interaction from "@fullcalendar/interaction";
import luxon from "@fullcalendar/luxon3";
import timeGrid from "@fullcalendar/timegrid";
import { CalendarDays, ChevronLeft, ChevronRight, Clock3, Inbox, Plus, RefreshCw, Settings2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { BookingEditor } from "@/features/inbox/booking-editor";
import { inQueue } from "@/features/inbox/queues";
import { api, type CalendarBooking, type CalendarSync } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import type { FollowUpTask } from "@/lib/types";
import "./calendar.css";

const plugins = [timeGrid, interaction, luxon];
const locales = [zh, ja];
const clock = { hour: "2-digit", minute: "2-digit", hour12: false } as const;

type Slot = { start: string; end: string };
type Editor = { task?: CalendarBooking | FollowUpTask; proposed?: Slot };

export default function CalendarView({
  tasks,
  timeZone,
  onBookingChange,
  onSettings,
}: {
  tasks: FollowUpTask[];
  timeZone: string;
  onBookingChange: (id: number, confirmed: boolean) => void;
  onSettings: () => void;
}) {
  const { t, language } = useI18n();
  const calendar = useRef<FullCalendar>(null);
  const [view, setView] = useState(() =>
    window.matchMedia("(max-width: 900px)").matches ? "timeGridDay" : "timeGridWeek",
  );
  const [title, setTitle] = useState("");
  const [loading, setLoading] = useState(false);
  const [failed, setFailed] = useState(false);
  const [range, setRange] = useState<Slot>();
  const [refresh, setRefresh] = useState(0);
  const [bookings, setBookings] = useState<CalendarBooking[]>([]);
  const [google, setGoogle] = useState<CalendarSync>();
  const [syncFailed, setSyncFailed] = useState(false);
  const [saving, setSaving] = useState(false);
  const [panel, setPanel] = useState<"pending" | "editor" | null>(null);
  const [editor, setEditor] = useState<Editor>({});
  const pending = tasks.filter((task) => inQueue(task, "pendingBookings"));
  const zone = timeZone || Intl.DateTimeFormat().resolvedOptions().timeZone;
  const task = editor.task;
  const pendingTitle = t("dashboard.pendingBookings");
  const getCalendar = () => calendar.current!.getApi();
  const reload = () => setRefresh((value) => value + 1);
  const events = useMemo<EventInput[]>(
    () => [
      ...bookings.map((row) => ({
        id: String(row.id),
        title: row.caller_name || row.caller_phone || row.title,
        start: row.start,
        end: row.end,
        classNames: google?.conflicts.includes(row.id) ? ["calendar-conflict"] : [],
        extendedProps: { row },
      })),
      ...(google?.busy ?? []).map((slot) => ({
        ...slot,
        title: t("calendar.busy"),
        allDay: false,
        editable: false,
        interactive: false,
        classNames: ["google-busy"],
      })),
    ],
    [bookings, google, t],
  );

  useEffect(() => {
    if (!range) return;
    let active = true;
    const { start, end } = range;
    async function local() {
      const result = await api.schedule(start, end);
      if (active) {
        setBookings(result.bookings);
        setFailed(false);
      }
    }
    async function load() {
      setLoading(true);
      await local();
      if (!active) return;
      const synced = await api.syncCalendar(start, end).catch(() => null);
      if (!active) return;
      setSyncFailed(!synced);
      if (synced) {
        setGoogle(synced);
        if (synced.changed.length || synced.cancelled.length) await local();
      } else {
        setGoogle(undefined);
      }
    }
    void load()
      .catch(() => {
        if (active) setFailed(true);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [range, refresh]);

  useEffect(() => {
    const refreshVisible = () => {
      if (!document.hidden && !loading && !saving) reload();
    };
    const timer = window.setInterval(refreshVisible, 30000);
    window.addEventListener("focus", refreshVisible);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener("focus", refreshVisible);
    };
  }, [loading, saving]);

  function openEditor(next: Editor) {
    setEditor(next);
    setPanel("editor");
  }

  // A drag is a proposal, not a write. Keep the original slot occupied until saved.
  function proposeMove({ event, revert }: { event: EventApi; revert: () => void }) {
    const proposed = { start: event.startStr, end: event.endStr };
    const row = event.extendedProps.row;
    revert();
    openEditor({ task: row, proposed });
  }

  function selectSlot(start: Date, end: Date) {
    getCalendar().unselect();
    openEditor({ proposed: { start: start.toISOString(), end: end.toISOString() } });
  }

  const customer = task && (task.caller_name || task.caller_phone || task.title);
  return (
    <section className="booking-calendar min-w-0 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="min-w-0">
          <h2 className="flex items-center gap-1 font-display text-lg font-semibold">
            {title}
            <label
              className="relative grid size-8 cursor-pointer place-items-center rounded-full text-muted-foreground hover:bg-muted focus-within:ring-2"
              title={t("calendar.jump")}
            >
              <CalendarDays className="size-4" />
              <input
                type="date"
                aria-label={t("calendar.jump")}
                className="absolute inset-0 size-full cursor-pointer opacity-0"
                onClick={(e) => e.currentTarget.showPicker?.()}
                onChange={(e) => {
                  if (e.target.value) getCalendar().gotoDate(e.target.value);
                  e.target.value = "";
                }}
              />
            </label>
          </h2>
          <p className="flex items-center gap-1.5 text-xs text-muted-foreground">
            <Clock3 className="size-3.5" />
            {zone}
            {google?.connected && <span>· Google Calendar</span>}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button
            size="icon"
            variant="ghost"
            title={t("settings.calendar")}
            aria-label={t("settings.calendar")}
            onClick={onSettings}
          >
            <Settings2 />
          </Button>
          <Button variant="outline" className="h-9 px-3" disabled={!pending.length} onClick={() => setPanel("pending")}>
            <Inbox />
            {pendingTitle}
            <span className="tabular-nums">{pending.length}</span>
          </Button>
          <Button className="h-9 px-3" onClick={() => openEditor({})}>
            <Plus />
            {t("calendar.create")}
          </Button>
        </div>
      </div>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1">
          <Button variant="outline" className="h-9" onClick={() => getCalendar().today()}>
            {t("calendar.today")}
          </Button>
          <Button variant="ghost" size="icon" aria-label={t("calendar.prev")} onClick={() => getCalendar().prev()}>
            <ChevronLeft />
          </Button>
          <Button variant="ghost" size="icon" aria-label={t("calendar.next")} onClick={() => getCalendar().next()}>
            <ChevronRight />
          </Button>
        </div>
        <Button
          className="ml-auto"
          variant="ghost"
          size="icon"
          onClick={reload}
          disabled={loading}
          title={t("action.refresh")}
          aria-label={t("action.refresh")}
        >
          <RefreshCw className={loading ? "animate-spin" : ""} />
        </Button>
        <Tabs value={view} onValueChange={(value) => getCalendar().changeView(value)}>
          <TabsList className="h-9 rounded-full">
            <TabsTrigger className="rounded-full px-4 py-1" value="timeGridDay">
              {t("calendar.day")}
            </TabsTrigger>
            <TabsTrigger className="rounded-full px-4 py-1" value="timeGridWeek">
              {t("calendar.week")}
            </TabsTrigger>
          </TabsList>
        </Tabs>
      </div>
      {(failed || syncFailed || !!google?.conflicts.length) && (
        <div role="alert" className="flex items-center gap-3 text-sm text-destructive">
          {t(failed ? "calendar.error" : syncFailed ? "calendar.syncFailed" : "calendar.syncConflict")}
          <Button variant="outline" size="sm" disabled={loading} onClick={reload}>
            {t("calendar.retry")}
          </Button>
        </div>
      )}
      <div aria-busy={loading} className="overflow-x-auto rounded-lg border">
        <div className={view === "timeGridWeek" ? "min-w-[650px]" : ""}>
          <FullCalendar
            ref={calendar}
            plugins={plugins}
            locales={locales}
            locale={language === "zh" ? "zh-cn" : language}
            timeZone={zone}
            initialView={view}
            headerToolbar={false}
            firstDay={1}
            height="max(420px, calc(100dvh - 280px))"
            datesSet={({ view, startStr, endStr }) => {
              setTitle(view.title);
              setView(view.type);
              setRange((current) =>
                current?.start === startStr && current.end === endStr ? current : { start: startStr, end: endStr },
              );
            }}
            allDaySlot={false}
            nowIndicator
            scrollTime="08:00:00"
            slotLabelFormat={clock}
            eventTimeFormat={clock}
            snapDuration="00:15:00"
            events={events}
            editable={!failed}
            selectable={!failed}
            selectMinDistance={4}
            select={({ start, end }) => selectSlot(start, end)}
            dateClick={({ date }) => {
              if (!failed) selectSlot(date, new Date(date.getTime() + 1800000));
            }}
            eventInteractive
            eventClick={({ event }) => {
              if (event.extendedProps.row) openEditor({ task: event.extendedProps.row });
            }}
            eventDrop={proposeMove}
            eventResize={proposeMove}
            eventContent={({ event, timeText, isStart }) => (
              <div className="overflow-hidden px-1 text-xs leading-4" title={timeText + " · " + event.title}>
                <span className="font-semibold">
                  {event.extendedProps.row?.is_test ? t("nav.test") + " · " : ""}
                  {event.title}
                </span>
                {(event.extendedProps.row || isStart) && <span className="block tabular-nums">{timeText}</span>}
              </div>
            )}
          />
        </div>
      </div>
      <Sheet
        open={!!panel}
        onOpenChange={(open) => {
          if (!open && !saving) setPanel(null);
        }}
      >
        <SheetContent className="gap-5 overflow-y-auto break-words">
          {panel === "pending" ? (
            <>
              <SheetHeader>
                <SheetTitle>{pendingTitle}</SheetTitle>
              </SheetHeader>
              <div className="divide-y">
                {pending.map((request) => (
                  <button
                    key={request.id}
                    className="block w-full rounded-md p-3 text-left text-sm hover:bg-muted"
                    onClick={() => openEditor({ task: request })}
                  >
                    <span className="font-medium">{request.caller_name || request.caller_phone || request.title}</span>
                    <span className="mt-1 block text-muted-foreground">{request.summary}</span>
                  </button>
                ))}
              </div>
            </>
          ) : (
            panel === "editor" && (
              <>
                <SheetHeader>
                  <SheetTitle className="pr-6">{customer || t("calendar.create")}</SheetTitle>
                  {task?.caller_phone && customer !== task.caller_phone && (
                    <SheetDescription>{task.caller_phone}</SheetDescription>
                  )}
                  {task?.summary && <SheetDescription className="whitespace-pre-wrap">{task.summary}</SheetDescription>}
                </SheetHeader>
                <BookingEditor
                  task={task}
                  onSaving={setSaving}
                  proposed={editor.proposed}
                  expectedVersion={task && "event_id" in task ? task.event_id : ""}
                  onChange={(id, confirmed, saved) => {
                    onBookingChange(id, confirmed);
                    setPanel(null);
                    const grid = calendar.current?.getApi();
                    if (!grid) return;
                    if (saved) {
                      grid.gotoDate(saved.start);
                      grid.scrollToTime(grid.formatIso(new Date(saved.start)).slice(11, 16));
                    }
                    reload();
                  }}
                />
              </>
            )
          )}
        </SheetContent>
      </Sheet>
    </section>
  );
}
