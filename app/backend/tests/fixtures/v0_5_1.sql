-- Synthetic shop exported with sqlite3.iterdump() from Listency v0.5.1 (f8033bd).
-- Keep this release schema independent of the current Database.init().
BEGIN TRANSACTION;

CREATE TABLE agent_evaluations (
  id TEXT PRIMARY KEY,
  status TEXT NOT NULL,
  scenario_count INTEGER NOT NULL,
  passed_count INTEGER NOT NULL,
  failed_count INTEGER NOT NULL,
  duration_ms INTEGER NOT NULL,
  results_json TEXT NOT NULL,
  created_at TEXT NOT NULL
);
INSERT INTO "agent_evaluations" VALUES('eval1','passed',1,1,0,0,'{"uses_scratch_database": true, "results": [{"name": "test"}]}','2026-07-30T20:00:00+00:00');

CREATE TABLE agents (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  system_prompt TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
INSERT INTO "agents" VALUES('default','Front Desk','Custom instructions: ask before booking.','2026-07-30T20:00:00+00:00');
INSERT INTO "agents" VALUES('night','Night','夜间只记录回电请求。','2026-07-30T20:00:00+00:00');

CREATE TABLE app_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  level TEXT NOT NULL,
  event TEXT NOT NULL,
  message TEXT NOT NULL,
  metadata_json TEXT,
  created_at TEXT NOT NULL
);
INSERT INTO "app_logs" VALUES(1,'info','twilio_call_started','Incoming test call.','{"session_id": "phone1"}','2026-07-30T20:00:00+00:00');

CREATE TABLE bookings (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  customer_name TEXT NOT NULL,
  booking_time TEXT NOT NULL,
  notes TEXT,
  idempotency_key TEXT,
  created_at TEXT NOT NULL
);
INSERT INTO "bookings" VALUES(1,'Alex','Monday at 10','Haircut','abc','2026-07-30T20:00:00+00:00');

CREATE TABLE business_profiles (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  content TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
INSERT INTO "business_profiles" VALUES('default','Test Salon','Walk-ins welcome.','2026-07-30T20:00:00+00:00');

CREATE TABLE follow_up_tasks (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_id TEXT,
  phone_call_id INTEGER,
  status TEXT NOT NULL,
  priority TEXT NOT NULL,
  type TEXT NOT NULL,
  title TEXT NOT NULL,
  summary TEXT NOT NULL,
  caller_name TEXT,
  caller_phone TEXT,
  due_at TEXT,
  source_event TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  completed_at TEXT
);
INSERT INTO "follow_up_tasks" VALUES(1,'phone1',1,'new','high','booking_request','Appointment','Haircut','Alex','+15550100101',NULL,'create_booking:abc','2026-07-30T20:00:00+00:00','2026-07-30T20:00:00+00:00',NULL);
INSERT INTO "follow_up_tasks" VALUES(2,'phone1',1,'in_progress','normal','callback','Return call','Morning','','+15550100101',NULL,'','2026-07-30T20:00:00+00:00','2026-07-30T20:00:00+00:00',NULL);
INSERT INTO "follow_up_tasks" VALUES(3,'mic1',NULL,'done','normal','booking_request','Test only','Sample','','',NULL,'','2026-07-30T20:00:00+00:00','2026-07-30T20:00:00+00:00','2026-07-30T20:00:00+00:00');

CREATE TABLE messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_id TEXT NOT NULL,
  role TEXT NOT NULL,
  content TEXT NOT NULL,
  created_at TEXT NOT NULL
);
INSERT INTO "messages" VALUES(1,'phone1','user','Do you have any openings?','2026-07-30T20:00:00+00:00');

CREATE TABLE phone_calls (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  provider TEXT NOT NULL,
  provider_call_id TEXT NOT NULL,
  provider_stream_id TEXT,
  session_id TEXT,
  from_number TEXT,
  to_number TEXT,
  business_hours_status TEXT,
  business_hours_policy TEXT,
  business_hours_mode TEXT,
  business_hours_reason TEXT,
  status TEXT NOT NULL,
  started_at TEXT NOT NULL,
  answered_at TEXT,
  ended_at TEXT,
  ended_reason TEXT,
  error_message TEXT
);
INSERT INTO "phone_calls" VALUES(1,'twilio','CAdemo','MZdemo','phone1','+15550100101','+15550100202','open','','','','completed','2026-07-30T20:00:00+00:00','2026-07-30T20:00:00+00:00','2026-07-30T20:00:00+00:00','agent_hung_up',NULL);

CREATE TABLE sessions (
  id TEXT PRIMARY KEY,
  provider TEXT NOT NULL,
  mode TEXT NOT NULL,
  started_at TEXT NOT NULL,
  ended_at TEXT,
  status TEXT NOT NULL,
  ended_reason TEXT,
  error_message TEXT,
  timeout_at TEXT
);
INSERT INTO "sessions" VALUES('phone1','gemini','phone_call','2026-07-30T20:00:00+00:00','2026-07-30T20:00:00+00:00','stopped','agent_hung_up',NULL,'2026-07-30T20:05:00+00:00');
INSERT INTO "sessions" VALUES('mic1','openai','test_call','2026-07-30T20:00:00+00:00','2026-07-30T20:00:00+00:00','timeout','timeout_5_minutes',NULL,'2026-07-30T20:00:00+00:00');

CREATE TABLE settings (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
INSERT INTO "settings" VALUES('active_agent_id','night','2026-07-30T20:00:00+00:00');
INSERT INTO "settings" VALUES('business_info_sections','{"business_type": "appointment", "location": "", "services": "Haircuts", "pricing": "", "booking_rules": "", "policies": "Call to reschedule.", "faq": "", "parking_accessibility": ""}','2026-07-30T20:00:00+00:00');
INSERT INTO "settings" VALUES('business_hours','{"timezone": "America/New_York", "weekly_hours": {"monday": [{"open": "09:00", "close": "17:00"}], "tuesday": [], "wednesday": [], "thursday": [], "friday": [], "saturday": [], "sunday": []}, "closures": [], "after_hours_mode": "take_callback", "after_hours_message": "", "open_hours_transfer_target": "", "after_hours_transfer_target": ""}','2026-07-30T20:00:00+00:00');
INSERT INTO "settings" VALUES('calendar_availability','{"adapter": "manual", "slots": [{"id": "morning", "label": "Monday morning", "start": "", "end": "", "capacity": 2, "metadata": {}}]}','2026-07-30T20:00:00+00:00');

CREATE TABLE tool_calls (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_id TEXT,
  tool_name TEXT NOT NULL,
  input_json TEXT NOT NULL,
  output_json TEXT,
  status TEXT NOT NULL,
  started_at TEXT NOT NULL,
  ended_at TEXT,
  error_message TEXT
);
INSERT INTO "tool_calls" VALUES(1,'phone1','create_booking','{"customer_name": "Alex"}','{"booking": {"id": 1, "customer_name": "Alex", "booking_time": "Monday at 10", "notes": "Haircut", "idempotency_key": "abc", "deduplicated": false}}','completed','2026-07-30T20:00:00+00:00','2026-07-30T20:00:00+00:00',NULL);

CREATE TABLE transcripts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_id TEXT NOT NULL,
  speaker TEXT NOT NULL,
  content TEXT NOT NULL,
  is_final INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL
);
INSERT INTO "transcripts" VALUES(1,'phone1','assistant','I can take a booking request.',1,'2026-07-30T20:00:00+00:00');
DELETE FROM "sqlite_sequence";
INSERT INTO "sqlite_sequence" VALUES('phone_calls',1);
INSERT INTO "sqlite_sequence" VALUES('messages',1);
INSERT INTO "sqlite_sequence" VALUES('transcripts',1);
INSERT INTO "sqlite_sequence" VALUES('app_logs',1);
INSERT INTO "sqlite_sequence" VALUES('bookings',1);
INSERT INTO "sqlite_sequence" VALUES('tool_calls',1);
INSERT INTO "sqlite_sequence" VALUES('follow_up_tasks',3);
COMMIT;
