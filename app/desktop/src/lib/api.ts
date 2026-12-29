import type {
  AgentProfile,
  AgentList,
  AppLogRecord,
  BusinessProfile,
  BusinessHoursConfig,
  BusinessHoursPayload,
  BusinessInfoSections,
  CalendarAvailability,
  CalendarAvailabilityPayload,
  DailyCalls,
  DiagnosticsExport,
  EvaluationRun,
  EvaluationScenario,
  FollowUpTask,
  LocalAnalytics,
  LogClearResult,
  LogExport,
  LogTimeWindow,
  LogPruneResult,
  ProviderInfo,
  PhoneCallRecord,
  PhoneStatus,
  PublicConfig,
  RuntimeStatus,
  SessionRecord,
  ToolCallRecord,
  ToolInfo,
  TranscriptRecord,
  TwilioDebuggerAlert,
  VoicePreviewCache,
  VoicePreviewRecord,
} from "./types";

const DEFAULT_API_BASE = "http://127.0.0.1:8765";
const CONFIGURED_API_BASE = import.meta.env.VITE_BACKEND_URL as string | undefined;
let apiBasePromise: Promise<string> | null = null;

async function resolveApiBase(): Promise<string> {
  if (CONFIGURED_API_BASE) {
    return CONFIGURED_API_BASE;
  }
  if (typeof window === "undefined" || !("__TAURI_INTERNALS__" in window)) {
    return DEFAULT_API_BASE;
  }

  apiBasePromise ??= import("@tauri-apps/api/core")
    .then(({ invoke }) => invoke<string>("backend_base_url"))
    .then((url) => (/^http:\/\/127\.0\.0\.1:\d+$/.test(url) ? url : DEFAULT_API_BASE))
    .catch(() => DEFAULT_API_BASE);
  return apiBasePromise;
}

async function websocketBase(): Promise<string> {
  return (await resolveApiBase()).replace(/^http/, "ws");
}

async function assetUrl(path: string): Promise<string> {
  if (/^https?:\/\//.test(path)) {
    return path;
  }
  return `${await resolveApiBase()}${path}`;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const apiBase = await resolveApiBase();
  const response = await fetch(`${apiBase}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? `Request failed: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export type Staff = { name: string; department: string; phone: string; start: string; end: string };
export type Reservation = { task_id: number; event_id: string; start: string; end: string; calendar_id: string };
export type CalendarBooking = Pick<FollowUpTask, "id" | "caller_name" | "caller_phone" | "title" | "summary" | "is_test">
  & Pick<Reservation, "event_id" | "start" | "end">;
export type CalendarSync = {
  connected: boolean;
  busy: { start: string; end: string }[];
  conflicts: number[];
  changed: number[];
  cancelled: number[];
};
export const api = {
  setCallLimit: (minutes: number) => request<{ minutes: number }>("/call-limit", {
    method: "PUT", body: JSON.stringify({minutes}),
  }),
  googleCalendar: () => request<{ id: string }>("/calendar/google"),
  saveCalendar: (id: string, credentials: string) => request<{ id: string }>("/calendar/google", {
    method: "PUT", body: JSON.stringify({ id, credentials }),
  }),
  schedule: (start: string, end: string) =>
    request<{ bookings: CalendarBooking[] }>(`/reservations?${new URLSearchParams({ start, end })}`),
  syncCalendar: (start: string, end: string) =>
    request<CalendarSync>(`/calendar/google/sync?${new URLSearchParams({ start, end })}`, { method: "POST" }),
  createBooking: (data: { name: string; phone: string; notes: string; start: string; end: string; sms: boolean }) =>
    request<{ booking: Reservation; sms: string }>("/reservations", { method: "POST", body: JSON.stringify(data) }),
  reservation: (id: number) => request<{ booking: Reservation | null }>(`/reservations/${id}`),
  manageBooking: (id: number, data: { version: string; start: string; end: string; cancel: boolean; sms: boolean }) =>
    request<{ booking: Reservation | null; sms: string }>(`/reservations/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  staff: () => request<Staff[]>("/staff"),
  saveStaff: (people: Staff[]) => request<Staff[]>("/staff", { method: "PUT", body: JSON.stringify(people) }),
  health: () => request<{ ok: boolean; runtime: RuntimeStatus }>("/health"),
  getConfig: () => request<PublicConfig>("/config"),
  saveConfig: (payload: {
    openai_api_key: string;
    gemini_api_key: string;
    openai_realtime_model: string;
    gemini_live_model: string;
    openai_realtime_mock: string;
    default_realtime_provider: string;
    openai_default_voice: string;
    gemini_default_voice: string;
    default_voice: string;
  } | {
    phone_provider: string;
    phone_connection_mode: string;
    phone_public_base_url: string;
    phone_realtime_provider: string;
    phone_transfer_target: string;
    cloudflared_bin: string;
    twilio_account_sid: string;
    twilio_auth_token: string;
    twilio_phone_number: string;
    twilio_phone_number_sid: string;
    telnyx_api_key: string;
    telnyx_call_control_app_id: string;
    telnyx_application_name: string;
    telnyx_phone_number: string;
  }) =>
    request<PublicConfig>("/config", {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  providers: () => request<{ providers: ProviderInfo[] }>("/providers"),
  dailyCalls: () => request<DailyCalls>("/dashboard/calls"),
  analytics: (window: LogTimeWindow) => request<{ analytics: LocalAnalytics }>(`/analytics?window=${encodeURIComponent(window)}`),
  phoneStatus: () => request<PhoneStatus>("/phone/status"),
  startPhoneConnection: () => request<{ connection: PhoneStatus["connection"]; phone: PhoneStatus }>("/phone/connection/start", { method: "POST" }),
  stopPhoneConnection: () => request<{ connection: PhoneStatus["connection"]; phone: PhoneStatus }>("/phone/connection/stop", { method: "POST" }),
  connectPhone: () => request<{ connection: PhoneStatus["connection"]; result: Record<string, string>; phone: PhoneStatus }>("/phone/connect", { method: "POST" }),
  provisionPhone: () => request<{ result: Record<string, string>; phone: PhoneStatus }>("/phone/provision", { method: "POST" }),
  twilioDebugger: (limit = 10, hours = 24) => request<{ alerts: TwilioDebuggerAlert[] }>(`/phone/twilio/debugger?limit=${limit}&hours=${hours}`),
  voicePreviewCache: () => request<VoicePreviewCache>("/voice-previews"),
  createVoicePreview: async (payload: { provider: string; voice: string; text?: string }) => {
    const preview = await request<VoicePreviewRecord>("/voice-preview", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    return { ...preview, audio_url: await assetUrl(preview.audio_url) };
  },
  runtimeStatus: () => request<RuntimeStatus>("/runtime/status"),
  startRuntime: () => request<RuntimeStatus>("/runtime/start", { method: "POST" }),
  stopRuntime: () => request<RuntimeStatus>("/runtime/stop", { method: "POST" }),
  startTestSession: (provider: string) =>
    request<{ id: string; provider: string; started_at: string; timeout_at: string }>("/sessions/test", {
      method: "POST",
      body: JSON.stringify({ provider }),
    }),
  stopSession: (id: string) => request(`/sessions/${id}/stop`, { method: "POST" }),
  sessionStreamUrl: async (id: string) => `${await websocketBase()}/sessions/${id}/stream`,
  sessions: (since?: string, limit = 100) => {
    const params = new URLSearchParams({ limit: String(limit) });
    if (since) params.set("since", since);
    return request<{ sessions: SessionRecord[] }>(`/sessions?${params.toString()}`);
  },
  transcripts: (sessionId?: string, limit = 100, since?: string) => {
    const params = new URLSearchParams({ limit: String(limit) });
    if (sessionId) params.set("session_id", sessionId);
    if (since) params.set("since", since);
    return request<{ transcripts: TranscriptRecord[] }>(`/transcripts?${params.toString()}`);
  },
  toolCalls: (sessionId?: string, limit = 100, since?: string) => {
    const params = new URLSearchParams({ limit: String(limit) });
    if (sessionId) params.set("session_id", sessionId);
    if (since) params.set("since", since);
    return request<{ tool_calls: ToolCallRecord[] }>(`/tool-calls?${params.toString()}`);
  },
  appLogs: (sessionId?: string, limit = 100, since?: string) => {
    const params = new URLSearchParams({ limit: String(limit) });
    if (sessionId) params.set("session_id", sessionId);
    if (since) params.set("since", since);
    return request<{ logs: AppLogRecord[] }>(`/app-logs?${params.toString()}`);
  },
  phoneCalls: (sessionId?: string, limit = 100, since?: string) => {
    const params = new URLSearchParams({ limit: String(limit) });
    if (sessionId) params.set("session_id", sessionId);
    if (since) params.set("since", since);
    return request<{ phone_calls: PhoneCallRecord[] }>(`/phone-calls?${params.toString()}`);
  },
  exportLogs: (since?: string, sessionId?: string) => {
    const params = new URLSearchParams();
    if (since) params.set("since", since);
    if (sessionId) params.set("session_id", sessionId);
    const query = params.toString();
    return request<LogExport>(`/logs/export${query ? `?${query}` : ""}`);
  },
  exportDiagnostics: () => request<DiagnosticsExport>("/diagnostics/export"),
  pruneLogs: (retentionDays = 30) =>
    request<LogPruneResult>("/logs/prune", {
      method: "POST",
      body: JSON.stringify({ retention_days: retentionDays }),
    }),
  clearLogs: () => request<LogClearResult>("/logs/clear", { method: "POST" }),
  tools: () => request<{ tools: ToolInfo[] }>("/tools"),
  setToolEnabled: (name: string, enabled: boolean) =>
    request<ToolInfo>(`/tools/${name}/enabled`, {
      method: "PUT",
      body: JSON.stringify({ enabled }),
    }),
  businessProfile: () => request<BusinessProfile>("/business-profile"),
  saveBusinessProfile: (payload: { name: string; content: string }) =>
    request<BusinessProfile>("/business-profile", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  businessHours: () => request<BusinessHoursPayload>("/business-hours"),
  saveBusinessHours: (payload: BusinessHoursConfig) =>
    request<BusinessHoursPayload>("/business-hours", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  businessInfoSections: () => request<{ sections: BusinessInfoSections }>("/business-info-sections"),
  saveBusinessInfoSections: (payload: BusinessInfoSections) =>
    request<{ sections: BusinessInfoSections }>("/business-info-sections", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  calendarAvailability: () => request<CalendarAvailabilityPayload>("/calendar-availability"),
  saveCalendarAvailability: (payload: CalendarAvailability) =>
    request<CalendarAvailabilityPayload>("/calendar-availability", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  followUpTasks: () => request<{ tasks: FollowUpTask[] }>("/follow-up-tasks?include_open=true"),
  updateFollowUpTaskStatus: (id: number, status: FollowUpTask["status"]) =>
    request<FollowUpTask>(`/follow-up-tasks/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),
  deleteFollowUpTask: (id: number) => request<{ deleted: FollowUpTask }>(`/follow-up-tasks/${id}`, { method: "DELETE" }),
  evaluationScenarios: () => request<{ scenarios: EvaluationScenario[] }>("/evaluations/scenarios"),
  evaluationRuns: (limit = 20) => request<{ runs: EvaluationRun[] }>(`/evaluations/runs?limit=${limit}`),
  evaluationRun: (id: string) => request<{ run: EvaluationRun }>(`/evaluations/runs/${encodeURIComponent(id)}`),
  runEvaluations: (scenarioIds: string[] = []) =>
    request<{ run: EvaluationRun }>("/evaluations/run", {
      method: "POST",
      body: JSON.stringify({ scenario_ids: scenarioIds }),
    }),
  agent: () => request<AgentProfile>("/agent"),
  saveAgent: (payload: { name: string; system_prompt: string }) =>
    request<AgentProfile>("/agent", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  agents: async () => {
    try {
      return await request<AgentList>("/agents");
    } catch (err) {
      if (err instanceof Error && /404|not found/i.test(err.message)) {
        const agent = await request<AgentProfile>("/agent");
        return { agents: [agent], active_agent_id: agent.id };
      }
      throw err;
    }
  },
  createAgent: (payload: { name: string; system_prompt: string }) =>
    request<AgentProfile>("/agents", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateAgent: (id: string, payload: { name: string; system_prompt: string }) =>
    request<AgentProfile>(`/agents/${encodeURIComponent(id)}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  deleteAgent: (id: string) =>
    request<{ deleted: AgentProfile; active_agent_id: string }>(`/agents/${encodeURIComponent(id)}`, {
      method: "DELETE",
    }),
  selectAgent: (id: string) => request<AgentProfile>(`/agents/${encodeURIComponent(id)}/select`, { method: "POST" }),
};
