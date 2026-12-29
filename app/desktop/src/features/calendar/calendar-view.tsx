import { useEffect, useRef, useState } from "react";
import FullCalendar from "@fullcalendar/react";
import type { EventApi, EventSourceFuncArg } from "@fullcalendar/core";
import ja from "@fullcalendar/core/locales/ja";
import zh from "@fullcalendar/core/locales/zh-cn";
import interaction from "@fullcalendar/interaction";
import luxon from "@fullcalendar/luxon3";
import timeGrid from "@fullcalendar/timegrid";
import { CalendarDays, ChevronLeft, ChevronRight, Clock3, Inbox, Plus, Settings2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { BookingEditor } from "@/features/inbox/booking-editor";
import { inQueue } from "@/features/inbox/queues";
import { api, type CalendarBooking } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import type { FollowUpTask } from "@/lib/types";
import "./calendar.css";

const plugins = [timeGrid, interaction, luxon];
const locales = [zh, ja];
const clock = { hour: "2-digit", minute: "2-digit", hour12: false } as const;

type Slot = { start: string; end: string };
type Editor = { task?: CalendarBooking | FollowUpTask; proposed?: Slot };

async function loadBookings({ startStr, endStr }: EventSourceFuncArg) {
  const { bookings } = await api.schedule(startStr, endStr);
  return bookings.map((row) => ({
    id: String(row.id),
    title: row.caller_name || row.caller_phone || row.title,
    start: row.start,
    end: row.end,
    extendedProps: { row },
  }));
}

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
  const [saving, setSaving] = useState(false);
  const [panel, setPanel] = useState<"pending" | "editor" | null>(null);
  const [editor, setEditor] = useState<Editor>({});
  const pending = tasks.filter((task) => inQueue(task, "pendingBookings"));
  const zone = timeZone || Intl.DateTimeFormat().resolvedOptions().timeZone;
  const task = editor.task;
  const pendingTitle = t("dashboard.pendingBookings");
  const getCalendar = () => calendar.current!.getApi();

  useEffect(() => {
    const refresh = () => {
      if (!document.hidden) calendar.current?.getApi().refetchEvents();
    };
    const timer = window.setInterval(refresh, 30000);
    window.addEventListener("focus", refresh);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener("focus", refresh);
    };
  }, []);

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
      {failed && (
        <div role="alert" className="flex items-center gap-3 text-sm text-destructive">
          {t("calendar.error")}
          <Button variant="outline" size="sm" onClick={() => getCalendar().refetchEvents()}>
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
            datesSet={({ view }) => {
              setTitle(view.title);
              setView(view.type);
            }}
            allDaySlot={false}
            nowIndicator
            scrollTime="08:00:00"
            slotLabelFormat={clock}
            eventTimeFormat={clock}
            snapDuration="00:15:00"
            events={loadBookings}
            loading={setLoading}
            eventSourceFailure={() => setFailed(true)}
            eventSourceSuccess={() => {
              setFailed(false);
            }}
            editable={!failed}
            selectable={!failed}
            selectMinDistance={4}
            select={({ start, end }) => selectSlot(start, end)}
            dateClick={({ date }) => {
              if (!failed) selectSlot(date, new Date(date.getTime() + 1800000));
            }}
            eventInteractive
            eventClick={({ event }) => openEditor({ task: event.extendedProps.row })}
            eventDrop={proposeMove}
            eventResize={proposeMove}
            eventContent={({ event, timeText }) => (
              <div className="overflow-hidden px-1 text-xs leading-4" title={timeText + " · " + event.title}>
                <span className="font-semibold">
                  {event.extendedProps.row.is_test ? t("nav.test") + " · " : ""}
                  {event.title}
                </span>
                <span className="block tabular-nums">{timeText}</span>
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
                    grid.refetchEvents();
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
