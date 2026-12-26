"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { api, StaffQuestion } from "@/lib/api";
import { QUESTIONS_CHANGED, inboxOrder } from "@/lib/chat";
import { formatDate } from "@/lib/clinical-terms";
import { type T, useT } from "@/lib/use-t";
import { IconAlert, IconCheck, IconMessage } from "@/components/icons";
import { EmptyState, ErrorNote, PageHeader, Skeleton, buttonPrimary, inputClass, linkButton, unitButton } from "@/components/ui";

type Tab = "open" | "answered";

/** Why the assistant passed the question on, from the answer it was sent from. */
function sentFrom(kind: string | null | undefined, t: T): string {
  switch (kind) {
    case undefined:
    case null:
      return t("Written to you directly.");
    case "medicine":
      return t("Sent from the assistant's answer: a question about medicines.");
    case "red_flag":
      return t("Sent from the assistant's answer: possible signs of an emergency.");
    case "out_of_scope":
      return t("Sent from the assistant's answer: a health question outside the plan.");
    case "not_understood":
      return t("Sent from the assistant's answer: a question it did not understand.");
    case "check":
    case "recipe":
    case "exercise":
      return t("Sent from the assistant's answer: a food, dish or exercise the plan does not have.");
    default:
      return t("Sent from the assistant's answer: a question the plan did not answer.");
  }
}

function QuestionCard({
  q,
  onReply,
}: {
  q: StaffQuestion;
  onReply: (q: StaffQuestion, text: string) => Promise<string | null>;
}) {
  const { t, lang } = useT();
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!draft.trim()) {
      setError(t("Write a reply first."));
      return;
    }
    setSending(true);
    setError(await onReply(q, draft.trim()));
    setSending(false);
  };

  return (
    <li className="rounded-xl border border-line bg-surface p-4 sm:p-5">
      <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
        <Link href={`/doctor/patients/${q.patient_id}`} className={`font-semibold text-clinical hover:underline ${linkButton}`}>
          {q.patient_name}
        </Link>
        <span className="text-sm text-ink-muted">{t("Asked {date}", { date: formatDate(q.asked_at, lang) })}</span>
      </div>
      {q.context.kind === "red_flag" && !q.answer && (
        <p className="mt-2 flex items-start gap-2 rounded-md border border-crit-line bg-crit-tint px-3 py-2 text-sm font-semibold text-crit-ink">
          <IconAlert className="mt-0.5 h-4.5 w-4.5 shrink-0" />
          {t("Possible emergency: the assistant told the patient to get emergency help now.")}
        </p>
      )}
      <blockquote className="mt-2 border-l-2 border-line-strong pl-3 text-[15px] leading-6 whitespace-pre-line text-ink">
        {q.question}
      </blockquote>
      <p className="mt-1.5 text-sm text-ink-muted">
        {sentFrom(q.context.kind, t)}{" "}
        {q.context.visit_id ? (
          <Link href={`/doctor/reports/${q.context.visit_id}`} className={linkButton}>
            {t("Open the approved plan")}
          </Link>
        ) : null}
      </p>
      {q.answer ? (
        <div className="mt-3 rounded-lg border border-ok-line bg-ok-tint/60 px-3.5 py-2.5">
          <p className="text-sm font-semibold text-ok-ink">
            {t("Replied by {name}, {date}", { name: q.answered_by ?? "", date: formatDate(q.answered_at ?? q.asked_at, lang) })}
          </p>
          <p className="mt-1 text-[15px] leading-6 whitespace-pre-line text-ink">{q.answer}</p>
        </div>
      ) : (
        <form onSubmit={submit} className="mt-3 space-y-2">
          <label className="block">
            <span className="text-sm font-semibold text-ink-strong">{t("Your reply")}</span>
            <textarea
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              maxLength={2000}
              rows={3}
              className={inputClass}
            />
          </label>
          <p className="text-xs text-ink-muted">{t("The patient reads your reply exactly as you write it.")}</p>
          <button type="submit" className={buttonPrimary} disabled={sending}>
            {sending ? t("Sending…") : t("Send reply")}
          </button>
          {error && (
            <p role="alert" className="text-sm text-crit-ink">
              {t(error)}
            </p>
          )}
        </form>
      )}
    </li>
  );
}

export default function DoctorQuestionsPage() {
  const { t } = useT();
  const [tab, setTab] = useState<Tab>("open");
  const [items, setItems] = useState<StaffQuestion[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [sent, setSent] = useState(false);

  useEffect(() => {
    let live = true;
    api
      .questions(tab)
      .then((list) => live && setItems(tab === "open" ? inboxOrder(list) : list))
      .catch((e) => live && setError((e as Error).message));
    return () => {
      live = false;
    };
  }, [tab]);

  const reply = async (q: StaffQuestion, text: string): Promise<string | null> => {
    try {
      await api.answerQuestion(q.id, text);
      setItems((list) => (list ?? []).filter((x) => x.id !== q.id));
      setSent(true);
      window.dispatchEvent(new Event(QUESTIONS_CHANGED));
      return null;
    } catch (e) {
      return (e as Error).message;
    }
  };

  if (error) return <ErrorNote message={error} />;

  return (
    <div className="max-w-3xl space-y-6">
      <PageHeader
        title={t("Patient questions")}
        subtitle={t(
          "Questions your patients sent from the plan assistant when their approved plan could not answer them. The patient reads your reply as you write it.",
        )}
      />

      <div role="group" aria-label={t("Show")} className="inline-flex rounded-md border border-line-strong bg-surface">
        {(["open", "answered"] as Tab[]).map((which) => (
          <button
            key={which}
            type="button"
            aria-pressed={tab === which}
            onClick={() => {
              if (which === tab) return;
              setSent(false);
              setItems(null);
              setTab(which);
            }}
            className={`${unitButton} min-h-10 px-4 text-sm`}
          >
            {which === "open" ? t("Waiting") : t("Answered")}
          </button>
        ))}
      </div>

      {sent && (
        <p role="status" className="flex items-center gap-2 rounded-lg border border-ok-line bg-ok-tint px-4 py-3 text-sm text-ok-ink">
          <IconCheck className="h-4.5 w-4.5" />
          {t("Reply sent. The patient will see it in the app.")}
        </p>
      )}

      {items === null ? (
        <Skeleton className="h-48" />
      ) : items.length === 0 ? (
        <EmptyState
          title={tab === "open" ? t("No questions waiting") : t("No answered questions yet")}
          hint={tab === "open" ? t("When a patient sends a question from the assistant, it appears here.") : undefined}
          icon={<IconMessage className="h-5 w-5" />}
        />
      ) : (
        <ul className="space-y-4">
          {items.map((q) => (
            <QuestionCard key={q.id} q={q} onReply={reply} />
          ))}
        </ul>
      )}
    </div>
  );
}
