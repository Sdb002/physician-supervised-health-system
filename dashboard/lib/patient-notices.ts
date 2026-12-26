/* What the patient's menu marks: a plan their doctor approved that they have
 * not opened yet, and how many of today's tasks are left.
 *
 * "Opened" is remembered on this device (localStorage), per account: the
 * newest approved visit whose report the patient has opened. On a second
 * phone the newest plan shows as new once more, until opened there. Nothing
 * here reaches the server, and nothing here reads a report: the menu learns
 * only that one is ready, as /me/dashboard already says. */

const seenKey = (userId: number) => `report-seen:${userId}`;

/** Sent by the Today page after a tick, so the menu's count follows at once. */
export const TASKS_CHANGED = "tasks-changed";
export type TasksChanged = { done: number; total: number };

export function seenReport(userId: number): number {
  if (typeof window === "undefined") return 0;
  return Number(window.localStorage.getItem(seenKey(userId))) || 0;
}

export function markReportSeen(userId: number, visitId: number): void {
  if (typeof window === "undefined" || visitId <= seenReport(userId)) return;
  window.localStorage.setItem(seenKey(userId), String(visitId));
}

/** The newest visit with an approved report, or 0. */
export function newestReady(items: { visit: { id: number }; report_ready: boolean }[]): number {
  return items.reduce((newest, item) => (item.report_ready && item.visit.id > newest ? item.visit.id : newest), 0);
}

/** "/patient/reports/12" -> 12, else null. */
export function openedReport(pathname: string): number | null {
  const match = /^\/patient\/reports\/(\d+)\/?$/.exec(pathname);
  return match ? Number(match[1]) : null;
}
