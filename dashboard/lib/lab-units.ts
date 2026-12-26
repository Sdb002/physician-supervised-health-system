/* Lab values typed on the intake form, in the unit the lab report prints them in.
 *
 * The record keeps glucose and the lipids in mg/dL, but Bangladeshi labs
 * mostly print mmol/L. A typed value used to go to the API as it was, so
 * 12 mmol/L of glucose was stored as 12 mg/dL (a diabetes missed, read as
 * dangerously low sugar) and 4-9 mmol/L was refused outright. The form now
 * says which unit a number is in, converts it and checks it before it is
 * sent: within what the API accepts (BiomarkersIn in src/api/schemas), and
 * not a value that must be in the other unit. lib/lab-units.test.ts fails
 * when a factor or a limit here changes.
 */

// mg/dL in 1 mmol/L, and µmol/L in 1 mg/dL of creatinine
export const GLUCOSE_MG_PER_MMOL = 18.016;
export const CHOLESTEROL_MG_PER_MMOL = 38.67;
export const TRIGLYCERIDE_MG_PER_MMOL = 88.57;
export const CREATININE_UMOL_PER_MG = 88.4;
/** Where the units split: a fasting glucose of 35 or less is mmol/L (35
 * mmol/L is 630 mg/dL; 35 mg/dL is a hypoglycaemic emergency, not a fasting
 * lab result), above 35 it is mg/dL. */
export const MAX_GLUCOSE_MMOL = 35;

export type LabKey =
  | "fasting_glucose"
  | "systolic_bp"
  | "diastolic_bp"
  | "hemoglobin"
  | "hba1c"
  | "creatinine"
  | "egfr"
  | "potassium"
  | "total_cholesterol"
  | "ldl_cholesterol"
  | "hdl_cholesterol"
  | "triglycerides";

interface OtherUnit {
  unit: string;
  /** a value in this unit x factor = the value in the record's unit */
  factor: number;
  /** decimals the record keeps after converting */
  decimals: number;
  /** decimals of the range the form quotes in this unit */
  rangeDecimals: number;
  /** above this, a value cannot be in this unit */
  highest?: number;
}

interface Lab {
  /** the record's unit, as the form shows it */
  unit: string;
  /** what the API accepts, in the record's unit */
  min: number;
  max: number;
  /** below this, a value cannot be in the record's unit: it
   * must be in the other one */
  lowestInUnit?: number;
  other?: OtherUnit;
}

const mmol = (factor: number, rangeDecimals: number, highest?: number): OtherUnit => ({
  unit: "mmol/L",
  factor,
  decimals: 0,
  rangeDecimals,
  highest,
});

export const LABS: Record<LabKey, Lab> = {
  fasting_glucose: {
    unit: "mg/dL",
    min: 10,
    max: 1000,
    lowestInUnit: MAX_GLUCOSE_MMOL + 1, // mg/dL results are whole numbers
    other: mmol(GLUCOSE_MG_PER_MMOL, 1, MAX_GLUCOSE_MMOL),
  },
  systolic_bp: { unit: "mmHg", min: 40, max: 300 },
  diastolic_bp: { unit: "mmHg", min: 20, max: 200 },
  hemoglobin: { unit: "g/dL", min: 1, max: 25 },
  hba1c: { unit: "%", min: 3, max: 20 },
  creatinine: {
    unit: "mg/dL",
    min: 0.1,
    max: 25,
    other: { unit: "µmol/L", factor: 1 / CREATININE_UMOL_PER_MG, decimals: 2, rangeDecimals: 0 },
  },
  egfr: { unit: "mL/min", min: 1, max: 200 },
  potassium: { unit: "mmol/L", min: 1.5, max: 10 },
  total_cholesterol: {
    unit: "mg/dL",
    min: 40,
    max: 1000,
    lowestInUnit: 20,
    other: mmol(CHOLESTEROL_MG_PER_MMOL, 2),
  },
  ldl_cholesterol: {
    unit: "mg/dL",
    min: 10,
    max: 600,
    lowestInUnit: 15,
    other: mmol(CHOLESTEROL_MG_PER_MMOL, 2),
  },
  hdl_cholesterol: {
    unit: "mg/dL",
    min: 5,
    max: 200,
    lowestInUnit: 5,
    other: mmol(CHOLESTEROL_MG_PER_MMOL, 2),
  },
  triglycerides: {
    unit: "mg/dL",
    min: 10,
    max: 5000,
    lowestInUnit: 20,
    other: mmol(TRIGLYCERIDE_MG_PER_MMOL, 2),
  },
};

/** The units a test can be typed in, the record's first. */
export function unitsOf(key: LabKey): string[] {
  const lab = LABS[key];
  return lab.other ? [lab.unit, lab.other.unit] : [lab.unit];
}

const scale = (decimals: number) => 10 ** decimals;
/** Rounds as Python does: an exact half goes to the even
 * neighbour (50 mmol/L of triglycerides is 4428.5, kept as 4428). */
function roundTo(x: number, d: number): number {
  const scaled = x * scale(d);
  const nearest = Math.round(scaled);
  const half = Math.abs(scaled % 1) === 0.5;
  return (half && nearest % 2 !== 0 ? nearest - 1 : nearest) / scale(d);
}
// the small allowance keeps 10.000000001 from rounding up to the next step
const ceilTo = (x: number, d: number) => Math.ceil(x * scale(d) - 1e-9) / scale(d);
const floorTo = (x: number, d: number) => Math.floor(x * scale(d) + 1e-9) / scale(d);

/** A typed value as the record keeps it: converted to the record's unit,
 * rounded to the decimals above. A value already in it is kept as typed. */
export function toRecord(key: LabKey, value: number, unit: string): number {
  const other = LABS[key].other;
  if (!other || unit !== other.unit) return value;
  return roundTo(value * other.factor, other.decimals);
}

/** The values the form takes in `unit`, both ends included. */
export function rangeIn(key: LabKey, unit: string): [number, number] {
  const lab = LABS[key];
  const other = lab.other;
  if (!other || unit !== other.unit) return [Math.max(lab.min, lab.lowestInUnit ?? lab.min), lab.max];
  const high = floorTo(lab.max / other.factor, other.rangeDecimals);
  return [ceilTo(lab.min / other.factor, other.rangeDecimals), Math.min(high, other.highest ?? high)];
}

function fits(key: LabKey, value: number, unit: string): boolean {
  const [low, high] = rangeIn(key, unit);
  const kept = toRecord(key, value, unit);
  return value >= low && value <= high && kept >= LABS[key].min && kept <= LABS[key].max;
}

export type Problem =
  /** outside what the chosen unit can be, inside what the other one can */
  | { kind: "low_for_unit" | "high_for_unit"; other: string }
  /** outside what either unit can be; `likely` names a known cause */
  | { kind: "range"; min: number; max: number; likely?: "g_per_l" | "ifcc" };

/** Why the form will not send `value` in `unit`, or null when it will. */
export function checkValue(key: LabKey, value: number, unit: string): Problem | null {
  if (Number.isFinite(value) && fits(key, value, unit)) return null;
  const [min, max] = rangeIn(key, unit);
  const other = unitsOf(key).find((u) => u !== unit);
  if (Number.isFinite(value) && other && fits(key, value, other)) {
    return { kind: value < min ? "low_for_unit" : "high_for_unit", other };
  }
  const above = Number.isFinite(value) && value > max;
  // a haemoglobin over 25 is g/L; an HbA1c over 20
  // is the IFCC value in mmol/mol (not converted)
  const likely = above && key === "hemoglobin" ? "g_per_l" : above && key === "hba1c" ? "ifcc" : undefined;
  return { kind: "range", min, max, ...(likely && { likely }) };
}
