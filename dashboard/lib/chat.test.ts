/* The plan assistant's wording helpers. Run with `npm test`. */

import assert from "node:assert/strict";
import { test } from "node:test";

import { STARTERS, inboxOrder, joinList, keepRecent, leftOutReason, unreadReplies, whenText, type ChatEntry } from "./chat.ts";

test("the doctor reads a possible emergency first, then the longest waiting", () => {
  const order = inboxOrder([
    { id: 3, context: { kind: "medicine" } },
    { id: 5, context: { kind: "red_flag" } },
    { id: 1, context: { kind: null } },
    { id: 4, context: { kind: "red_flag" } },
  ]).map((q) => q.id);
  assert.deepEqual(order, [4, 5, 1, 3]);
});

test("when a dish is planned reads as days and meals", () => {
  const when = [
    { day: "saturday", meal: "lunch" },
    { day: "tuesday", meal: "dinner" },
  ];
  assert.equal(whenText(when, "en"), "Saturday lunch and Tuesday dinner");
  assert.equal(whenText(when, "bn"), "শনিবার দুপুরের খাবার ও মঙ্গলবার রাতের খাবার");
  const week = ["saturday", "sunday", "monday", "tuesday", "wednesday"].map((day) => ({ day, meal: "breakfast" }));
  assert.equal(whenText(week, "en"), "Saturday breakfast, Sunday breakfast, Monday breakfast and 2 more");
  assert.equal(whenText(week, "bn").endsWith("আরও ২টি"), true);
  assert.equal(whenText([], "en"), "");
});

test("lists join as people say them", () => {
  assert.equal(joinList(["a"], "en"), "a");
  assert.equal(joinList(["a", "b", "c"], "en"), "a, b and c");
  assert.equal(joinList(["ক", "খ"], "bn"), "ক ও খ");
});

test("why a food is left out names the condition or the food choice", () => {
  assert.equal(
    leftOutReason({ tags: ["high_sodium"], conditions: ["hypertension"], restrictions: [] }, "en"),
    "high in salt (high blood pressure)",
  );
  assert.equal(
    leftOutReason({ tags: ["contains_beef"], conditions: [], restrictions: ["no_beef"] }, "en"),
    "your food choice: No beef",
  );
  assert.equal(
    leftOutReason({ tags: ["contains_beef"], conditions: [], restrictions: ["no_beef"] }, "bn"),
    "আপনার খাবারের পছন্দ: গরুর মাংস নয়",
  );
  assert.equal(
    leftOutReason({ tags: ["high_sugar", "solid_fat"], conditions: ["diabetes", "high_cholesterol"], restrictions: [] }, "en"),
    "high in sugar and solid cooking fat (diabetes and high cholesterol)",
  );
});

test("a reply counts as new until the patient has opened it", () => {
  assert.equal(
    unreadReplies([
      { answer: null, seen_at: null },
      { answer: "Yes", seen_at: null },
      { answer: "No", seen_at: "2026-11-30T10:00:00" },
    ]),
    1,
  );
});

test("the conversation kept on the device is the recent part only", () => {
  const entries: ChatEntry[] = Array.from({ length: 50 }, (_, i) => ({ role: "patient", text: `q${i}` }));
  const kept = keepRecent(entries);
  assert.equal(kept.length, 40);
  assert.deepEqual(kept[0], { role: "patient", text: "q10" });
});

test("there are as many starting questions in Bangla as in English", () => {
  assert.equal(STARTERS.bn.length, STARTERS.en.length);
});
