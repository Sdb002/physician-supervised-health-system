"use client";

import { useEffect, useState } from "react";
import { api, PatientAdherence } from "@/lib/api";
import { formatDate, weekdayName } from "@/lib/clinical-terms";
import { useT } from "@/lib/use-t";
import { IconCheck } from "@/components/icons";
import { Card, Skeleton } from "@/components/ui";

type Day = PatientAdherence["recent"][number];

/** "2026-11-09" as a local calendar date: new Date("2026-11-09") is UTC
 * midnight, the day before west of Greenwich. */
const calendarDate = (iso: string) => {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(y, m - 1, d);
};

const DOT: Record<Day["status"], string> = {
  complete: "bg-clinical text-white",
  partial: "border-2 border-clinical bg-clinical-tint text-clinical",
  missed: "border-2 border-dashed border-line-strong text-ink-muted",
  today: "border-2 border-clinical text-clinical",
  none: "bg-surface-soft text-ink-muted",
};

const STATUS: Record<Day["status"], string> = {
  complete: "All done",
  partial: "Some done",
  missed: "Not done",
  today: "Today",
  none: "No plan yet",
};

/** The patient's daily task list as their doctor sees it: the streak, the
 * last seven days and a 30-day count. The ticks are the patient's own. */
export function AdherenceCard({ patientId }: { patientId: number }) {
  const { t, n, lang } = useT();
  const [view, setView] = useState<PatientAdherence | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    api.patientTasks(patientId).then(setView).catch(() => setFailed(true));
  }, [patientId]);

  if (failed) return null;

  return (
    <Card title={t("Daily tasks")} description={t("Ticked off by the patient on their phone; nothing checks them.")}>
      {view === null ? (
        <Skeleton className="h-20" />
      ) : view.plan === null ? (
        <p className="text-sm text-ink-soft">{t("No approved plan yet, so no daily tasks.")}</p>
      ) : (
        <div className="space-y-4">
          <dl className="grid grid-cols-2 gap-3 text-sm">
            <div>
              <dt className="text-ink-muted">{t("Streak")}</dt>
              <dd className="font-semibold text-ink">
                {view.streak.current === 1
                  ? t("1 day in a row")
                  : t("{count} days in a row", { count: view.streak.current })}
              </dd>
              <dd className="text-xs text-ink-muted">{t("Best: {count}", { count: view.streak.best })}</dd>
            </div>
            <div>
              <dt className="text-ink-muted">{t("Today")}</dt>
              <dd className="font-semibold text-ink">
                {t("{done} of {total} done", { done: view.today.done, total: view.today.total })}
              </dd>
            </div>
          </dl>

          <ol className="flex gap-1" aria-label={t("The last seven days")}>
            {view.recent.map((day) => {
              const label = `${formatDate(calendarDate(day.date), lang, false)}: ${t(STATUS[day.status])}${
                day.total ? ` (${t("{done} of {total} done", { done: day.done, total: day.total })})` : ""
              }`;
              return (
                <li key={day.date} className="flex min-w-0 flex-1 flex-col items-center gap-1" title={label}>
                  <span
                    className={`flex h-8 w-8 items-center justify-center rounded-full text-xs font-semibold ${DOT[day.status]}`}
                  >
                    {day.status === "complete" ? (
                      <IconCheck className="h-4 w-4" strokeWidth={3} />
                    ) : (
                      n(Number(day.date.slice(8, 10)))
                    )}
                  </span>
                  <span className="text-xs text-ink-muted">{weekdayName(day.weekday, lang, true)}</span>
                  <span className="sr-only">{label}</span>
                </li>
              );
            })}
          </ol>

          {view.window.with_plan > 0 && (
            <p className="text-sm text-ink-soft">
              {t("Of the last {days} days with a plan: {complete} all done, {partial} partly done, {missed} not done.", {
                days: view.window.with_plan,
                complete: view.window.complete,
                partial: view.window.partial,
                missed: view.window.missed,
              })}
            </p>
          )}
        </div>
      )}
    </Card>
  );
}
