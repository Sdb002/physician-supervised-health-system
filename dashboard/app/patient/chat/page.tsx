"use client";

import { FormEvent, KeyboardEvent, useEffect, useRef, useState } from "react";
import { api, ApiError, ChatReply, PatientQuestion } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { REPLIES_SEEN, keepRecent, loadConversation, saveConversation, type ChatEntry } from "@/lib/chat";
import { formatDate } from "@/lib/clinical-terms";
import { useLang } from "@/lib/use-lang";
import type { Lang } from "@/lib/use-lang";
import { ChatReplyView, Welcome } from "@/components/chat-reply";
import { IconMessage, IconSend, IconStethoscope } from "@/components/icons";
import { PageHeader, buttonPrimary, buttonSecondary, inputClass, linkButton } from "@/components/ui";

const L = {
  en: {
    title: "Ask about your plan",
    subtitle: "Answers come only from the plan your doctor approved.",
    you: "You:",
    assistant: "Assistant:",
    yourQuestion: "Your question",
    placeholder: "Type your question…",
    send: "Send",
    looking: "Looking in your plan…",
    failed: "That did not go through. Check your connection and try again.",
    retry: "Try again",
    fromPlan: (name: string, date: string) => `From the plan ${name} approved on ${date}.`,
    aiRead: "An AI service helped read your question.",
    aiNote:
      "An AI service (Claude, by Anthropic) reads what you type to work out what you are asking. It does not write the answers: they always come from your approved plan.",
    forward: "Send this question to my doctor",
    writeDoctor: "Write to my doctor",
    forwardLabel: "Your question for your doctor",
    forwardSend: "Send to my doctor",
    cancel: "Cancel",
    sent: "Sent to your doctor. Their reply will appear at the top of this page.",
    noDoctor: "You do not have a doctor in the app yet, so there is no one to send this to.",
    tooMany: "You already have many questions waiting for your doctor. Please wait for a reply.",
    sendFailed: "Your question was not sent. Check your connection and try again.",
    sending: "Sending…",
    yourQuestions: "Your questions to your doctor",
    waiting: "Waiting for a reply",
    replied: (name: string, date: string) => `${name} replied, ${date}`,
    asked: (date: string) => `Asked ${date}`,
    newReply: "New",
    clear: "Clear conversation",
  },
  bn: {
    title: "পরিকল্পনা নিয়ে জিজ্ঞাসা",
    subtitle: "উত্তর আসে শুধু আপনার চিকিৎসকের অনুমোদিত পরিকল্পনা থেকে।",
    you: "আপনি:",
    assistant: "সহকারী:",
    yourQuestion: "আপনার প্রশ্ন",
    placeholder: "আপনার প্রশ্ন লিখুন…",
    send: "পাঠান",
    looking: "আপনার পরিকল্পনায় খুঁজছি…",
    failed: "প্রশ্নটি পাঠানো যায়নি। ইন্টারনেট সংযোগ দেখে আবার চেষ্টা করুন।",
    retry: "আবার চেষ্টা করুন",
    fromPlan: (name: string, date: string) => `${name} ${date} তারিখে যে পরিকল্পনা অনুমোদন করেছেন, তা থেকে।`,
    aiRead: "প্রশ্নটি বুঝতে একটি এআই সেবা সাহায্য করেছে।",
    aiNote:
      "আপনি কী জানতে চাইছেন তা বুঝতে একটি এআই সেবা (Anthropic-এর Claude) আপনার লেখা পড়ে। উত্তর সে লেখে না: উত্তর সবসময় আসে আপনার অনুমোদিত পরিকল্পনা থেকে।",
    forward: "প্রশ্নটি আমার চিকিৎসককে পাঠান",
    writeDoctor: "চিকিৎসককে লিখুন",
    forwardLabel: "চিকিৎসকের জন্য আপনার প্রশ্ন",
    forwardSend: "চিকিৎসককে পাঠান",
    cancel: "বাতিল",
    sent: "আপনার চিকিৎসকের কাছে পাঠানো হয়েছে। উত্তর এই পাতার উপরে দেখা যাবে।",
    noDoctor: "অ্যাপে এখনো আপনার কোনো চিকিৎসক নেই, তাই পাঠানোর মতো কেউ নেই।",
    tooMany: "আপনার অনেকগুলো প্রশ্ন চিকিৎসকের উত্তরের অপেক্ষায় আছে। অনুগ্রহ করে উত্তরের জন্য অপেক্ষা করুন।",
    sendFailed: "প্রশ্নটি পাঠানো হয়নি। ইন্টারনেট সংযোগ দেখে আবার চেষ্টা করুন।",
    sending: "পাঠানো হচ্ছে…",
    yourQuestions: "চিকিৎসকের কাছে আপনার প্রশ্ন",
    waiting: "উত্তরের অপেক্ষায়",
    replied: (name: string, date: string) => `${name}-এর উত্তর, ${date}`,
    asked: (date: string) => `${date} তারিখে জিজ্ঞেস করেছেন`,
    newReply: "নতুন",
    clear: "কথোপকথন মুছুন",
  },
} as const;

const MAX_QUESTION = 500;
const MAX_FOR_DOCTOR = 1000;
/** the answers that are a part of the approved plan, and say which */
const READ_FROM_PLAN = new Set<ChatReply["kind"]>([
  "meals", "exercise_day", "recipe", "exercise", "check", "avoid_list", "eat_list", "why", "salt", "doctor_notes",
]);

function AssistantBubble({ lang, children }: { lang: Lang; children: React.ReactNode }) {
  return (
    <li className="flex items-start gap-2.5">
      <span
        aria-hidden="true"
        className="mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-clinical-tint text-clinical"
      >
        <IconMessage className="h-4.5 w-4.5" />
      </span>
      <div className="min-w-0 max-w-[calc(100%-2.75rem)] flex-1 rounded-2xl rounded-tl-md border border-line bg-surface-soft px-4 py-3 text-[15px] leading-6 text-ink sm:flex-none sm:max-w-[85%]">
        <span className="sr-only">{L[lang].assistant} </span>
        {children}
      </div>
    </li>
  );
}

function PatientBubble({ lang, text }: { lang: Lang; text: string }) {
  return (
    <li className="flex justify-end">
      <p className="max-w-[85%] rounded-2xl rounded-tr-md bg-clinical px-4 py-2.5 text-[15px] leading-6 whitespace-pre-line text-on-clinical">
        <span className="sr-only">{L[lang].you} </span>
        {text}
      </p>
    </li>
  );
}

/** The form that sends a question to the doctor, prefilled and editable. */
function ForwardForm({
  lang,
  initial,
  onSend,
  onCancel,
}: {
  lang: Lang;
  initial: string;
  onSend: (text: string) => Promise<void>;
  onCancel: () => void;
}) {
  const t = L[lang];
  const [text, setText] = useState(initial);
  const [sending, setSending] = useState(false);
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!text.trim()) return;
    setSending(true);
    try {
      await onSend(text.trim());
    } finally {
      setSending(false);
    }
  };
  return (
    <form onSubmit={submit} className="mt-3 space-y-2">
      <label className="block">
        <span className="text-sm font-semibold text-ink-strong">{t.forwardLabel}</span>
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          maxLength={MAX_FOR_DOCTOR}
          rows={3}
          className={inputClass}
          autoFocus
        />
      </label>
      <div className="flex flex-wrap gap-2">
        <button type="submit" className={buttonPrimary} disabled={sending || !text.trim()}>
          <IconStethoscope className="h-4.5 w-4.5" />
          {sending ? t.sending : t.forwardSend}
        </button>
        <button type="button" className={buttonSecondary} onClick={onCancel} disabled={sending}>
          {t.cancel}
        </button>
      </div>
    </form>
  );
}

function DoctorReplies({ lang, questions, fresh }: { lang: Lang; questions: PatientQuestion[]; fresh: Set<number> }) {
  const t = L[lang];
  return (
    <section aria-labelledby="doctor-replies" className="rounded-xl border border-line bg-surface">
      <h2 id="doctor-replies" className="font-display border-b border-line px-4 py-3 text-lg font-bold text-ink sm:px-5">
        {t.yourQuestions}
      </h2>
      <ul className="divide-y divide-line">
        {questions.map((q) => (
          <li key={q.id} className="px-4 py-3.5 sm:px-5">
            <p className="text-[15px] font-medium leading-6 whitespace-pre-line text-ink">{q.question}</p>
            <p className="text-xs text-ink-muted">{t.asked(formatDate(q.asked_at, lang))}</p>
            {q.answer ? (
              <div className="mt-2 rounded-lg border border-ok-line bg-ok-tint/60 px-3.5 py-2.5">
                <p className="flex flex-wrap items-center gap-2 text-sm font-semibold text-ok-ink">
                  {t.replied(q.answered_by ?? "", formatDate(q.answered_at ?? q.asked_at, lang))}
                  {fresh.has(q.id) && (
                    <span className="rounded-full bg-crit-tint px-2 text-xs font-bold leading-5 text-crit-ink">{t.newReply}</span>
                  )}
                </p>
                <p className="mt-1 text-[15px] leading-6 whitespace-pre-line text-ink">{q.answer}</p>
              </div>
            ) : (
              <p className="mt-1.5 inline-flex rounded-full border border-watch-line bg-watch-tint px-2.5 text-xs font-semibold leading-6 text-watch-ink">
                {t.waiting}
              </p>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}

export default function PatientChatPage() {
  const [lang] = useLang();
  const t = L[lang];
  const { session } = useAuth();
  const userId = session?.user.id ?? 0;
  // the conversation so far on this device, this tab (the shell shows a page
  // only once the session is known, so the account is known here)
  const [entries, setEntries] = useState<ChatEntry[]>(() => (userId ? loadConversation(userId) : []));
  const [draft, setDraft] = useState("");
  const [pending, setPending] = useState(false);
  const [questions, setQuestions] = useState<PatientQuestion[]>([]);
  const [fresh, setFresh] = useState<Set<number>>(new Set());
  const [aiOn, setAiOn] = useState(false);
  // which answer's "send to my doctor" form is open (-1: the general one)
  const [forwarding, setForwarding] = useState<number | null>(null);
  const [forwardNote, setForwardNote] = useState<{ at: number; text: string; ok: boolean } | null>(null);
  const endRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    if (userId) saveConversation(userId, entries);
  }, [entries, userId]);

  useEffect(() => {
    api.health().then((h) => setAiOn(Boolean(h.assistant_ai))).catch(() => {});
    api
      .myQuestions()
      .then((list) => {
        setQuestions(list);
        const unread = list.filter((q) => q.answer !== null && q.seen_at === null).map((q) => q.id);
        if (unread.length) {
          setFresh(new Set(unread));
          api
            .markRepliesSeen()
            .then(() => window.dispatchEvent(new Event(REPLIES_SEEN)))
            .catch(() => {});
        }
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    endRef.current?.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "end" });
  }, [entries.length, pending]);

  const ask = async (text: string) => {
    const question = text.trim().slice(0, MAX_QUESTION);
    if (!question || pending) return;
    setDraft("");
    setForwardNote(null);
    setEntries((list) => keepRecent([...list, { role: "patient", text: question }]));
    setPending(true);
    try {
      const reply = await api.askAssistant(question);
      setEntries((list) => keepRecent([...list, { role: "assistant", reply, asked: question }]));
    } catch {
      setEntries((list) => keepRecent([...list, { role: "error", asked: question }]));
    } finally {
      setPending(false);
      inputRef.current?.focus();
    }
  };

  const submit = (e: FormEvent) => {
    e.preventDefault();
    ask(draft);
  };

  const onKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    // Enter sends, Shift+Enter is a new line; never while a Bangla keyboard is composing a word
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      ask(draft);
    }
  };

  const sendToDoctor = async (at: number, text: string, kind: string | null) => {
    try {
      await api.sendQuestion(text, kind);
      setQuestions(await api.myQuestions());
      setForwarding(null);
      setForwardNote({ at, text: t.sent, ok: true });
    } catch (e) {
      const status = e instanceof ApiError ? e.status : 0;
      setForwardNote({ at, text: status === 409 ? t.noDoctor : status === 429 ? t.tooMany : t.sendFailed, ok: false });
    }
  };

  const clear = () => {
    setEntries([]);
    setForwarding(null);
    setForwardNote(null);
  };

  const footer = (reply: ChatReply, asked: string, at: number) => {
    // the fixed answers (an emergency, a medicine, a question outside the plan) are not read from it
    const plan = READ_FROM_PLAN.has(reply.kind) ? reply.plan : null;
    return (
      <div className="mt-3 space-y-1 border-t border-line pt-2 text-xs text-ink-muted">
        {plan && <p>{t.fromPlan(plan.approved_by, formatDate(plan.approved_at, lang))}</p>}
        {reply.understood_by === "ai" && <p>{t.aiRead}</p>}
        {reply.forward &&
          (reply.doctor_available ? (
            forwarding === at ? (
              <ForwardForm
                lang={lang}
                initial={asked}
                onSend={(text) => sendToDoctor(at, text, reply.kind)}
                onCancel={() => setForwarding(null)}
              />
            ) : forwardNote?.at === at && forwardNote.ok ? null : (
              <button type="button" className={`${linkButton} mt-1`} onClick={() => setForwarding(at)}>
                <IconStethoscope className="h-4 w-4" />
                {t.forward}
              </button>
            )
          ) : (
            <p>{t.noDoctor}</p>
          ))}
        {forwardNote?.at === at && (
          <p role="status" className={`text-sm ${forwardNote.ok ? "text-ok-ink" : "text-high-ink"}`}>
            {forwardNote.text}
          </p>
        )}
      </div>
    );
  };

  return (
    <div lang={lang} className="mx-auto max-w-3xl space-y-5">
      <PageHeader
        title={t.title}
        subtitle={t.subtitle}
        action={
          entries.length > 0 ? (
            <button type="button" className={buttonSecondary} onClick={clear}>
              {t.clear}
            </button>
          ) : undefined
        }
      />

      {questions.length > 0 && <DoctorReplies lang={lang} questions={questions} fresh={fresh} />}

      <section className="rounded-xl border border-line bg-surface p-3.5 sm:p-5">
        <ol role="log" aria-live="polite" aria-relevant="additions" className="space-y-4">
          <AssistantBubble lang={lang}>
            <Welcome lang={lang} onAsk={ask} />
          </AssistantBubble>
          {entries.map((entry, i) =>
            entry.role === "patient" ? (
              <PatientBubble key={i} lang={lang} text={entry.text} />
            ) : entry.role === "assistant" ? (
              <AssistantBubble key={i} lang={lang}>
                <ChatReplyView reply={entry.reply} lang={lang} onAsk={ask} />
                {footer(entry.reply, entry.asked, i)}
              </AssistantBubble>
            ) : (
              <AssistantBubble key={i} lang={lang}>
                <p role="alert" className="text-high-ink">
                  {t.failed}
                </p>
                <button type="button" className={`${linkButton} mt-1.5`} onClick={() => ask(entry.asked)} disabled={pending}>
                  {t.retry}
                </button>
              </AssistantBubble>
            ),
          )}
          {pending && (
            <AssistantBubble lang={lang}>
              <span className="flex items-center gap-1.5" aria-hidden="true">
                {[0, 1, 2].map((d) => (
                  <span
                    key={d}
                    className="h-2 w-2 rounded-full bg-ink-muted motion-safe:animate-pulse"
                    style={{ animationDelay: `${d * 150}ms` }}
                  />
                ))}
              </span>
              <span className="sr-only">{t.looking}</span>
            </AssistantBubble>
          )}
        </ol>
        <div ref={endRef} />
      </section>

      {/* above the menu bar on a phone, at the foot of the window on a computer */}
      <div className="sticky bottom-[calc(4.75rem+env(safe-area-inset-bottom))] z-10 md:bottom-4">
        <form onSubmit={submit} className="flex items-end gap-2 rounded-xl border border-line-strong bg-surface p-2 shadow-sm">
          <label htmlFor="assistant-question" className="sr-only">
            {t.yourQuestion}
          </label>
          <textarea
            id="assistant-question"
            ref={inputRef}
            value={draft}
            onChange={(e) => {
              setDraft(e.target.value);
              e.target.style.height = "auto";
              e.target.style.height = `${Math.min(e.target.scrollHeight, 128)}px`;
            }}
            onKeyDown={onKeyDown}
            maxLength={MAX_QUESTION}
            rows={1}
            placeholder={t.placeholder}
            className="max-h-32 min-h-11 flex-1 resize-none rounded-lg bg-transparent px-2.5 py-2.5 text-base text-ink placeholder:text-ink-muted focus:outline-none sm:text-[15px]"
          />
          <button type="submit" className={`${buttonPrimary} min-h-11`} disabled={pending || !draft.trim()}>
            <IconSend className="h-4.5 w-4.5" />
            <span className="hidden sm:inline">{t.send}</span>
            <span className="sr-only sm:hidden">{t.send}</span>
          </button>
        </form>
      </div>

      <div className="space-y-2 pb-2">
        {forwarding === -1 ? (
          <ForwardForm
            lang={lang}
            initial=""
            onSend={(text) => sendToDoctor(-1, text, null)}
            onCancel={() => setForwarding(null)}
          />
        ) : (
          <button type="button" className={linkButton} onClick={() => setForwarding(-1)}>
            <IconStethoscope className="h-4 w-4" />
            {t.writeDoctor}
          </button>
        )}
        {forwardNote?.at === -1 && (
          <p role="status" className={`text-sm ${forwardNote.ok ? "text-ok-ink" : "text-high-ink"}`}>
            {forwardNote.text}
          </p>
        )}
        {aiOn && <p className="text-xs leading-5 text-ink-muted">{t.aiNote}</p>}
      </div>
    </div>
  );
}
