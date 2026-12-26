/* Typed lab values in the lab report's unit, and the check before submit. Run with
 * `npm test`. */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";

import {
  CHOLESTEROL_MG_PER_MMOL,
  CREATININE_UMOL_PER_MG,
  GLUCOSE_MG_PER_MMOL,
  LABS,
  type LabKey,
  MAX_GLUCOSE_MMOL,
  TRIGLYCERIDE_MG_PER_MMOL,
  checkValue,
  rangeIn,
  toRecord,
  unitsOf,
} from "./lab-units.ts";

const REPO = join(import.meta.dirname, "..", "..");
// the Python sources are checked out with CRLF on Windows
const read = (...path: string[]) => readFileSync(join(REPO, ...path), "utf-8").replace(/\r\n/g, "\n");

test("12 mmol/L of glucose is never sent as 12 mg/dL", () => {
  // the case that was stored as dangerously low sugar
  assert.deepEqual(checkValue("fasting_glucose", 12, "mg/dL"), { kind: "low_for_unit", other: "mmol/L" });
  assert.equal(checkValue("fasting_glucose", 12, "mmol/L"), null);
  assert.equal(toRecord("fasting_glucose", 12, "mmol/L"), 216);
});

test("4-9 mmol/L of glucose is taken, not refused", () => {
  for (const mmol of [4, 5.5, 7, 7.4, 9]) {
    assert.equal(checkValue("fasting_glucose", mmol, "mmol/L"), null, `${mmol}`);
    assert.deepEqual(checkValue("fasting_glucose", mmol, "mg/dL"), { kind: "low_for_unit", other: "mmol/L" });
  }
  assert.equal(toRecord("fasting_glucose", 7.4, "mmol/L"), 133);
  assert.equal(toRecord("fasting_glucose", 7, "mmol/L"), 126);
});

test("a mg/dL glucose typed as mmol/L is caught", () => {
  assert.deepEqual(checkValue("fasting_glucose", 133, "mmol/L"), { kind: "high_for_unit", other: "mg/dL" });
  assert.equal(checkValue("fasting_glucose", 133, "mg/dL"), null);
  assert.equal(toRecord("fasting_glucose", 133, "mg/dL"), 133);
});

test("glucose splits at 35", () => {
  assert.equal(checkValue("fasting_glucose", 35, "mmol/L"), null);
  assert.deepEqual(checkValue("fasting_glucose", 35, "mg/dL"), { kind: "low_for_unit", other: "mmol/L" });
  assert.equal(checkValue("fasting_glucose", 36, "mg/dL"), null);
  assert.deepEqual(checkValue("fasting_glucose", 36, "mmol/L"), { kind: "high_for_unit", other: "mg/dL" });
});

test("lipids in mmol/L convert with the standard factors", () => {
  assert.equal(toRecord("total_cholesterol", 5.2, "mmol/L"), 201);
  assert.equal(toRecord("ldl_cholesterol", 3.36, "mmol/L"), 130);
  assert.equal(toRecord("hdl_cholesterol", 1.04, "mmol/L"), 40);
  assert.equal(toRecord("triglycerides", 1.69, "mmol/L"), 150);
  // 4428.5 rounds to even, as Python's round does
  assert.equal(toRecord("triglycerides", 50, "mmol/L"), 4428);
  for (const key of ["total_cholesterol", "ldl_cholesterol", "hdl_cholesterol", "triglycerides"] as const) {
    assert.deepEqual(unitsOf(key), ["mg/dL", "mmol/L"]);
  }
  // a mmol/L value typed under mg/dL, and a mg/dL value under mmol/L
  assert.deepEqual(checkValue("total_cholesterol", 5.2, "mg/dL"), { kind: "low_for_unit", other: "mmol/L" });
  assert.deepEqual(checkValue("hdl_cholesterol", 1.04, "mg/dL"), { kind: "low_for_unit", other: "mmol/L" });
  assert.deepEqual(checkValue("triglycerides", 12, "mg/dL"), { kind: "low_for_unit", other: "mmol/L" });
  assert.deepEqual(checkValue("total_cholesterol", 210, "mmol/L"), { kind: "high_for_unit", other: "mg/dL" });
  assert.deepEqual(checkValue("hdl_cholesterol", 45, "mmol/L"), { kind: "high_for_unit", other: "mg/dL" });
});

test("creatinine can be typed in µmol/L", () => {
  assert.equal(toRecord("creatinine", 88, "µmol/L"), 1);
  assert.equal(toRecord("creatinine", 75, "µmol/L"), 0.85);
  assert.deepEqual(checkValue("creatinine", 88, "mg/dL"), { kind: "high_for_unit", other: "µmol/L" });
  assert.deepEqual(checkValue("creatinine", 1.0, "µmol/L"), { kind: "low_for_unit", other: "mg/dL" });
  assert.equal(checkValue("creatinine", 0.85, "mg/dL"), null);
});

test("a value no unit can hold gives the range, and a known cause", () => {
  assert.deepEqual(checkValue("fasting_glucose", 1500, "mg/dL"), { kind: "range", min: 36, max: 1000 });
  assert.deepEqual(checkValue("fasting_glucose", 0.2, "mmol/L"), { kind: "range", min: 0.6, max: 35 });
  assert.deepEqual(checkValue("hemoglobin", 130, "g/dL"), { kind: "range", min: 1, max: 25, likely: "g_per_l" });
  assert.deepEqual(checkValue("hba1c", 48, "%"), { kind: "range", min: 3, max: 20, likely: "ifcc" });
  assert.deepEqual(checkValue("systolic_bp", 12, "mmHg"), { kind: "range", min: 40, max: 300 });
  assert.equal(checkValue("potassium", 5.4, "mmol/L"), null);
  assert.equal(checkValue("hba1c", Number.NaN, "%")?.kind, "range");
});

test("every value the form takes is one the API accepts", () => {
  for (const key of Object.keys(LABS) as LabKey[]) {
    const { min, max } = LABS[key];
    for (const unit of unitsOf(key)) {
      const [low, high] = rangeIn(key, unit);
      for (let i = 0; i <= 400; i++) {
        const value = Math.min(high, low + ((high - low) * i) / 400);
        assert.equal(checkValue(key, value, unit), null, `${key} ${value} ${unit}`);
        const kept = toRecord(key, value, unit);
        assert.ok(kept >= min && kept <= max, `${key} ${value} ${unit} -> ${kept}`);
      }
    }
  }
});

test("the factors and the unit splits do not drift", () => {
  assert.equal(GLUCOSE_MG_PER_MMOL, 18.016);
  assert.equal(CHOLESTEROL_MG_PER_MMOL, 38.67);
  assert.equal(TRIGLYCERIDE_MG_PER_MMOL, 88.57);
  assert.equal(CREATININE_UMOL_PER_MG, 88.4);
  assert.equal(MAX_GLUCOSE_MMOL, 35);
  // below these a lipid cannot be mg/dL
  assert.equal(LABS.total_cholesterol.lowestInUnit, 20);
  assert.equal(LABS.ldl_cholesterol.lowestInUnit, 15);
  assert.equal(LABS.hdl_cholesterol.lowestInUnit, 5);
  assert.equal(LABS.triglycerides.lowestInUnit, 20);
});

test("the limits are the API's", () => {
  const source = read("src", "api", "schemas", "__init__.py");
  const body = /class BiomarkersIn\(BaseModel\):([\s\S]*?)\n\n\nclass /.exec(source)?.[1] ?? "";
  const fields = [...body.matchAll(/^\s+(\w+): float \| None = Field\(None, ge=([\d.]+), le=([\d.]+)/gm)];
  assert.deepEqual(fields.map((m) => m[1]).sort(), Object.keys(LABS).sort());
  for (const [, key, ge, le] of fields) {
    assert.equal(LABS[key as LabKey].min, Number(ge), key);
    assert.equal(LABS[key as LabKey].max, Number(le), key);
  }
});
