/* The physician's view of a plan against the daily targets. Run with `npm test`. */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";

import { nutrientName } from "./clinical-terms.ts";
import { coverageRows, nutrientUnit, shortfalls } from "./nutrient-coverage.ts";

const TARGETS = {
  kcal: 2200, protein_g: 71, fiber_g: 28, iron_mg: 27, calcium_mg: 1000, zinc_mg: 11,
  folate_ug: 600, vit_a_ug: 770, vit_c_mg: 85, potassium_mg: 2900,
};
const PLAN = {
  totals: {
    kcal: 1726.9, protein_g: 81.8, fiber_g: 38.8, iron_mg: 23.2, calcium_mg: 846.2, zinc_mg: 13.3,
    folate_ug: 403.5, vit_a_ug: 440.4, vit_c_mg: 203.9, sodium_mg: 1980.8, potassium_mg: 1450,
  },
  coverage: {
    protein_g: 115, fiber_g: 138, iron_mg: 86, calcium_mg: 85, zinc_mg: 121,
    folate_ug: 67, vit_a_ug: 57, vit_c_mg: 240, potassium_mg: 50,
  },
};
const statuses = (rows: ReturnType<typeof coverageRows>) => Object.fromEntries(rows.map((r) => [r.nutrient, r.status]));

test("every nutrient with a target is listed once, in one order for every patient", () => {
  const rows = coverageRows(PLAN, TARGETS, []);
  assert.deepEqual(rows.map((r) => r.nutrient), [
    "protein_g", "fiber_g", "iron_mg", "calcium_mg", "zinc_mg", "potassium_mg", "folate_ug", "vit_a_ug", "vit_c_mg",
  ]);
  assert.deepEqual(rows[2], { nutrient: "iron_mg", amount: 23.2, target: 27, percent: 86, status: "short" });
});

test("a nutrient is short under 100%, furthest from its target first", () => {
  const rows = coverageRows(PLAN, TARGETS, []);
  assert.deepEqual(
    shortfalls(rows).map((r) => [r.nutrient, r.percent]),
    [["potassium_mg", 50], ["vit_a_ug", 57], ["folate_ug", 67], ["calcium_mg", 85], ["iron_mg", 86]]
  );
  const exact = coverageRows({ ...PLAN, coverage: { iron_mg: 100, calcium_mg: 99 } }, TARGETS, []);
  assert.deepEqual(statuses(exact), { iron_mg: "met", calcium_mg: "short" });
});

test("a kidney patient's plan is never called short of potassium", () => {
  const rows = coverageRows(PLAN, TARGETS, ["potassium_mg"]);
  assert.equal(statuses(rows).potassium_mg, "no_target");
  assert.ok(!shortfalls(rows).some((r) => r.nutrient === "potassium_mg"));
});

test("a plan with no figures gives no rows", () => {
  assert.deepEqual(coverageRows({}, TARGETS, []), []);
  assert.deepEqual(coverageRows({ coverage: {} }, TARGETS, []), []);
});

test("every nutrient the engine sets a target for has a name in both languages and a unit", () => {
  const yaml = readFileSync(join(import.meta.dirname, "..", "..", "data", "reference", "rdi_values.yaml"), "utf-8");
  const keys = new Set([...yaml.matchAll(/^ {4}(\w+_(?:g|mg|ug)):/gm)].map((m) => m[1]));
  assert.equal(keys.size, 9);
  for (const key of keys) {
    const words = key.replace(/_/g, " ");
    assert.notEqual(nutrientName(key).toLowerCase(), words, key);
    assert.match(nutrientName(key, "bn"), /^[\u0980-\u09ff ]+$/, key);
    assert.ok(["g", "mg", "ug"].includes(nutrientUnit(key)), key);
  }
});
