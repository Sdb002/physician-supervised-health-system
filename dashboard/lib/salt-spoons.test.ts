/* A day's cooking salt in teaspoons. Run with `npm test`. */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";

import { SALT_G_PER_TEASPOON, saltTeaspoons } from "./salt-spoons.ts";

const REPO = join(import.meta.dirname, "..", "..");
const read = (...path: string[]) => readFileSync(join(REPO, ...path), "utf-8");

test("the pages say the amount in the words the report uses", () => {
  // the same table tests/test_salt_spoons.py holds src/diet/salt_spoons.py to
  const { cases } = JSON.parse(read("tests", "fixtures", "salt_spoons.json"));
  assert.ok(cases.length > 10);
  for (const { grams, en, bn } of cases) {
    assert.equal(saltTeaspoons(grams), en, `${grams} g`);
    assert.equal(saltTeaspoons(grams, "bn"), bn, `${grams} g`);
  }
});

test("a teaspoon is the cited one", () => {
  const cited = /^ {2}grams_per_teaspoon: ([\d.]+)/m.exec(read("data", "reference", "household_measures.yaml"));
  assert.equal(SALT_G_PER_TEASPOON, Number(cited?.[1]));
});

test("the spoon never holds more salt than the plan allows", () => {
  const SIZES: Record<string, number> = { "¼": 1 / 4, "⅓": 1 / 3, "½": 1 / 2, "⅔": 2 / 3, "¾": 3 / 4 };
  for (let tenths = 15; tenths <= 200; tenths++) {
    const grams = tenths / 10;
    const [, whole, sign] = /^(\d*)(\D?) teaspoons?$/.exec(saltTeaspoons(grams)) ?? assert.fail(saltTeaspoons(grams));
    const held = (Number(whole || 0) + (SIZES[sign] ?? 0)) * SALT_G_PER_TEASPOON;
    assert.ok(held <= grams + 1e-9, `${grams} g as ${saltTeaspoons(grams)} is ${held} g`);
    // and never so much less that the food is needlessly bland
    assert.ok(grams - held < SALT_G_PER_TEASPOON / 4, `${grams} g as ${saltTeaspoons(grams)} is ${held} g`);
  }
});

test("the printed week has a short unit", () => {
  assert.equal(saltTeaspoons(4.2, "en", true), "⅔ tsp");
  assert.equal(saltTeaspoons(1, "en", true), "less than ¼ tsp");
  assert.equal(saltTeaspoons(0, "en", true), "none");
  assert.equal(saltTeaspoons(4.2, "bn", true), "⅔ চা চামচ");
});
