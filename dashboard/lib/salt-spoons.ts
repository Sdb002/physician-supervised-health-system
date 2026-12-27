/* A day's cooking salt in teaspoons, as a patient is told it.
 *
 * The plan holds each day's salt in grams, the most the day can take and stay
 * under its sodium limit. Few homes weigh salt, so the pages show a teaspoon
 * measure, rounded DOWN to one a cook can fill: the spoon never holds more
 * salt than the plan allows. Mirrors src/diet/salt_spoons.py, which words the
 * report; lib/salt-spoons.test.ts holds the two to the same words. */

import type { Lang } from "@/lib/use-lang";

/** Grams of salt in a level teaspoon (data/reference/household_measures.yaml). */
export const SALT_G_PER_TEASPOON = 6;

const PARTS: readonly [number, string][] = [
  [3 / 4, "¾"],
  [2 / 3, "⅔"],
  [1 / 2, "½"],
  [1 / 3, "⅓"],
  [1 / 4, "¼"],
];
const EPSILON = 1e-9;

/** The largest teaspoon measure holding no more than `grams` of salt: 4.2 g
 * is "⅔ teaspoon" (4 g), as ¾ (4.5 g) would be too much. `short` says "tsp",
 * for the narrow column of the printed week. */
export function saltTeaspoons(grams: number, lang: Lang = "en", short = false): string {
  const bn = lang === "bn";
  if (grams <= 0) return bn ? "একটুও নয়" : "none";
  const spoons = grams / SALT_G_PER_TEASPOON;
  const whole = Math.floor(spoons + EPSILON);
  const [part, sign] = PARTS.find(([size]) => spoons - whole >= size - EPSILON) ?? [0, ""];
  if (!whole && !sign) return bn ? "¼ চা চামচের কম" : `less than ¼ ${short ? "tsp" : "teaspoon"}`;
  const amount = `${whole ? whole.toLocaleString(bn ? "bn-BD" : "en") : ""}${sign}`;
  if (bn) return `${amount} চা চামচ`;
  return `${amount} ${short ? "tsp" : whole + part > 1 ? "teaspoons" : "teaspoon"}`;
}

/** How to use the measure, beside every amount: it is one person's. */
export const TEASPOON_HOW: Record<Lang, string> = {
  en: "Fill the teaspoon level, not heaped. When you cook for more people, use this much for each of them.",
  bn: "চা চামচ সমান করে ভরুন, উঁচু করে নয়। কয়েকজনের জন্য একসাথে রাঁধলে জনপ্রতি এই পরিমাণ লবণ দিন।",
};
