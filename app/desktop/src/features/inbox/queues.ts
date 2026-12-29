import type { FollowUpTask } from "@/lib/types";

export type DashboardQueue = "requests" | "pendingBookings" | "pendingCallbacks";
export type InboxTarget = { queue: DashboardQueue; taskId?: number };

export function inQueue(task: FollowUpTask, queue: DashboardQueue) {
  if (task.is_test || (task.status !== "new" && task.status !== "in_progress")) return false;
  const booking = task.type === "booking_request";
  if (booking && (task.has_reservation || task.booking_cancelled)) return false;
  if (queue === "pendingBookings") return booking;
  if (queue === "pendingCallbacks") return task.type === "callback";
  return true;
}
