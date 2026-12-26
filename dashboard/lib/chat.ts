/* The plan assistant's wording helpers: how the parts of an answer read in
 * English and Bangla. The answer itself is the server's (src/chat): which
 * dishes, foods and exercises of the approved plan, and why. Nothing here
 * decides anything; it only says what the answer holds. */

import type { ChatLeftOut, ChatReply, ChatWhen, PatientQuestion } from "./api.ts";
import { avoidReasonName, conditionName, mealName, weekdayName } from "./clinical-terms.ts";
import { dietaryRestrictionLabel } from "./patient-options.ts";
import { translate } from "./ui-text.ts";
import type { Lang } from "./use-lang.ts";

/** Questions to start with, in the reader's language. */
export const STARTERS: Record<Lang, string[]> = {
  en: [
    "What do I eat today?",
    "What exercise today?",
    "What should I avoid?",
    "How much salt today?",
    "Why this plan?",
    "What did my doctor say?",
  ],
  bn: [
    "আজ কী খাব?",
    "আজ কী ব্যায়াম করব?",
    "কী খাওয়া যাবে না?",
    "আজ কতটুকু লবণ?",
    "কেন এই পরিকল্পনা?",
    "ডাক্তার কী বলেছেন?",
  ],
};

const AND: Record<Lang, string> = { en: " and ", bn: " ও " };
const MORE: Record<Lang, (n: string) => string> = {
  en: (n) => `${n} more`,
  bn: (n) => `আরও ${n}টি`,
};

const digits = (n: number, lang: Lang) => n.toLocaleString(lang === "bn" ? "bn-BD" : "en");

/** "Saturday lunch, Tuesday dinner and 2 more". */
export function whenText(when: ChatWhen[] | undefined, lang: Lang, shown = 3): string {
  const items = (when ?? []).map((w) => `${weekdayName(w.day, lang)} ${mealName(w.meal, lang).toLowerCase()}`);
  if (items.length <= shown) return joinList(items, lang);
  return joinList([...items.slice(0, shown), MORE[lang](digits(items.length - shown, lang))], lang);
}

/** "a, b and c" (Bangla: "a, b ও c"). */
export function joinList(items: string[], lang: Lang): string {
  if (items.length <= 1) return items.join("");
  return `${items.slice(0, -1).join(", ")}${AND[lang]}${items[items.length - 1]}`;
}

/** Why a food is left out: "high in salt (high blood pressure)", or the
 * patient's own food choice ("your food choice: No beef"). */
export function leftOutReason(entry: Pick<ChatLeftOut, "tags" | "conditions" | "restrictions">, lang: Lang): string {
  const restrictionTags = new Set(entry.tags.filter((t) => t.startsWith("contains_")));
  const tags = entry.tags.filter((t) => !restrictionTags.has(t)).map((t) => avoidReasonName(t, lang));
  // mid-sentence, so "high blood pressure", not the heading form
  const conditions = entry.conditions.map((c) => (lang === "en" ? conditionName(c, lang).toLowerCase() : conditionName(c, lang)));
  const parts: string[] = [];
  if (tags.length) parts.push(conditions.length ? `${joinList(tags, lang)} (${joinList(conditions, lang)})` : joinList(tags, lang));
  else if (conditions.length) parts.push(joinList(conditions, lang));
  if (entry.restrictions.length) {
    const choices = entry.restrictions.map((r) => translate(lang, dietaryRestrictionLabel(r)));
    parts.push(lang === "bn" ? `আপনার খাবারের পছন্দ: ${joinList(choices, lang)}` : `your food choice: ${joinList(choices, lang)}`);
  }
  return parts.join("; ");
}

/** Sent by the assistant page once the doctor's replies have been shown, so
 * the menu's mark goes at once. */
export const REPLIES_SEEN = "assistant-replies-seen";

/** Sent by the doctor's inbox after a reply, so the menu's count follows. */
export const QUESTIONS_CHANGED = "patient-questions-changed";

/** The doctor's inbox, waiting questions in the order to read them: a
 * possible emergency first, then the longest waiting. */
export function inboxOrder<T extends { id: number; context: { kind?: string | null } }>(questions: T[]): T[] {
  return [...questions].sort(
    (a, b) => Number(b.context.kind === "red_flag") - Number(a.context.kind === "red_flag") || a.id - b.id,
  );
}

/** Replies from the doctor the patient has not opened yet. */
export const unreadReplies = (questions: Pick<PatientQuestion, "answer" | "seen_at">[]) =>
  questions.filter((q) => q.answer !== null && q.seen_at === null).length;

/* The conversation on this device, for this tab only (sessionStorage): it
 * survives moving between pages and is gone when the browser closes, so a
 * shared phone does not keep a patient's questions. Nothing is stored on the
 * server but the questions sent to the doctor. */

export type ChatEntry =
  | { role: "patient"; text: string }
  | { role: "assistant"; reply: ChatReply; asked: string }
  | { role: "error"; asked: string };

export const KEEP_ENTRIES = 40;
const chatKey = (userId: number) => `assistant:${userId}`;

export function loadConversation(userId: number): ChatEntry[] {
  if (typeof window === "undefined") return [];
  try {
    const saved = JSON.parse(window.sessionStorage.getItem(chatKey(userId)) ?? "[]");
    return Array.isArray(saved) ? saved : [];
  } catch {
    return [];
  }
}

export function keepRecent(entries: ChatEntry[]): ChatEntry[] {
  return entries.slice(-KEEP_ENTRIES);
}

export function saveConversation(userId: number, entries: ChatEntry[]): void {
  if (typeof window === "undefined") return;
  try {
    window.sessionStorage.setItem(chatKey(userId), JSON.stringify(keepRecent(entries)));
  } catch {
    // a full or blocked storage only loses the history, not the answer on screen
  }
}
