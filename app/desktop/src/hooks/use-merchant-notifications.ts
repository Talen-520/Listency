import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";

import { inQueue } from "@/features/inbox/queues";
import { useI18n } from "@/lib/i18n";
import { safeGetLocalStorageItem, safeSetLocalStorageItem } from "@/lib/safe-storage";
import type { FollowUpTask, PhoneStatus } from "@/lib/types";

const desktopKey = "listency.desktopNotificationsEnabled";
const native = "__TAURI_INTERNALS__" in window;
const categories = ["booking", "missed", "review"] as const;
type Category = (typeof categories)[number];
type Permission = NotificationPermission | "unsupported";

function permission(): Permission {
  if (native) return "granted";
  return window.Notification?.permission ?? "unsupported";
}

function category(task: FollowUpTask): Category {
  if (task.type === "booking_request") return "booking";
  if (task.source_event === "missed_call" || task.source_event === "phone_session_start_failed") return "missed";
  return "review";
}

async function sendDesktop(title: string, body: string, id: string, open: () => void) {
  if (native) {
    const { invoke } = await import("@tauri-apps/api/core");
    await invoke("plugin:notification|notify", { options: { title, body } });
    return;
  }
  const notification = new Notification(title, { body, tag: id });
  notification.onclick = () => {
    window.focus();
    notification.close();
    open();
  };
}

export function useMerchantNotifications(
  tasks: FollowUpTask[], available: boolean, openTask: (id: number) => void,
  phone: PhoneStatus, openPhone: () => void,
) {
  const { t } = useI18n();
  const [desktop, setDesktop] = useState(() => safeGetLocalStorageItem(desktopKey) === "true");
  const [access, setAccess] = useState(permission);
  const [pending, setPending] = useState(false);
  const [enabled, setEnabled] = useState(() => ({
    booking: safeGetLocalStorageItem("listency.notify.booking") !== "false",
    missed: safeGetLocalStorageItem("listency.notify.missed") !== "false",
    review: safeGetLocalStorageItem("listency.notify.review") !== "false",
  }));
  const lastId = useRef<number | null>(null);
  const notifiedIncident = useRef<number | null>(null);

  useEffect(() => {
    const recovery = phone.recovery;
    const id = "phone-recovery";
    if (!recovery?.enabled || recovery.state === "idle") {
      if (notifiedIncident.current !== null) {
        toast.dismiss(id);
        if (phone.configured && recovery?.enabled) toast.success(t("phone.recovered"));
        notifiedIncident.current = null;
      }
      return;
    }
    if (recovery.state !== "failed" || notifiedIncident.current === recovery.incident) return;
    notifiedIncident.current = recovery.incident;
    const title = t("phone.recoveryFailed");
    const description = t("phone.retryingBackground");
    toast.error(title, {
      id, description, duration: Infinity,
      action: { label: t("settings.phone"), onClick: openPhone },
    });
    if (desktop && permission() === "granted" && (!document.hasFocus() || document.hidden)) {
      void sendDesktop(title, description, id, openPhone).catch(() => {
        // The in-app alert remains available if the OS rejects the desktop notification.
      });
    }
  }, [phone.recovery, phone.configured, desktop, openPhone, t]);

  useEffect(() => {
    const sync = () => setAccess(permission());
    window.addEventListener("focus", sync);
    return () => window.removeEventListener("focus", sync);
  }, []);

  useEffect(() => {
    if (!available) return;
    // SQLite task IDs are monotonic. Prime once, even when the first successful list is empty.
    const cursor = lastId.current;
    for (const task of tasks) {
      lastId.current = Math.max(lastId.current ?? 0, task.id);
      if (cursor === null || task.id <= cursor || task.status !== "new" || !inQueue(task, "requests")) continue;
      const kind = category(task);
      if (!enabled[kind]) continue;
      const id = "listency-task-" + task.id;
      const title = kind === "review" ? t("analytics.task." + task.type, t("notifications.review")) : t("notifications." + kind);
      const open = () => openTask(task.id);
      const show = () => toast(title, {
        id,
        duration: 8000,
        description: t("notifications." + kind + "Body"),
        action: { label: t("nav.inbox"), onClick: open },
      });
      if (desktop && permission() === "granted" && (!document.hasFocus() || document.hidden)) {
        void sendDesktop(title, t("notifications." + kind + "Body"), id, open).catch(show);
      } else {
        show();
      }
    }
    lastId.current ??= 0;
  }, [tasks, available, enabled, desktop, openTask, t]);

  async function toggleDesktop(value: boolean) {
    setPending(true);
    try {
      if (value) {
        const result = native || permission() === "default" ? await Notification.requestPermission() : permission();
        setAccess(result);
        if (result !== "granted") {
          toast.error(t("settings.notificationsDenied"));
          return;
        }
      }
      setDesktop(value);
      safeSetLocalStorageItem(desktopKey, String(value));
      toast.success(t(value ? "toast.notificationsEnabled" : "toast.notificationsDisabled"));
    } catch {
      toast.error(t("settings.notificationsUnsupported"));
    } finally {
      setPending(false);
    }
  }

  function toggle(kind: Category, checked: boolean) {
    setEnabled((values) => ({ ...values, [kind]: checked }));
    safeSetLocalStorageItem("listency.notify." + kind, String(checked));
  }

  return { categories, enabled, toggle, desktop: desktop && access === "granted", access, pending, toggleDesktop };
}

export type MerchantNotifications = ReturnType<typeof useMerchantNotifications>;
