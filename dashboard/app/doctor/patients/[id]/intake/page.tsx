"use client";

import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, Patient } from "@/lib/api";
import { pid } from "@/lib/format";
import { LABS, LabKey, Problem, checkValue, toRecord, unitsOf } from "@/lib/lab-units";
import { T, useT } from "@/lib/use-t";
import {
  ErrorNote,
  PageHeader,
  PatientBanner,
  Skeleton,
  buttonPrimary,
  inputClass,
  linkButton,
  unitButton,
} from "@/components/ui";

/* Reference wording shown next to each field so the cutoffs the engine
 * applies are visible at the moment of entry. Display text only - the
 * engine reads its thresholds from data/reference/*.yaml. The cutoffs are in
 * the record's unit (LABS in lib/lab-units.ts); a value typed in another unit
 * shows what it is entered as. */
const BIOMARKERS: readonly { key: LabKey; label: string; normal: string; group?: string }[] = [
  {
    key: "fasting_glucose",
    label: "Fasting glucose",
    normal: "70–99 normal, 100–125 prediabetes, 126+ diabetes range (ADA)",
  },
  {
    key: "systolic_bp",
    label: "Systolic blood pressure",
    normal: "Under 120 normal, 130–139 stage 1, 140+ stage 2 (ACC/AHA)",
  },
  {
    key: "diastolic_bp",
    label: "Diastolic blood pressure",
    normal: "Under 80 normal, 80–89 stage 1, 90+ stage 2 (ACC/AHA)",
  },
  {
    key: "hemoglobin",
    label: "Haemoglobin",
    normal: "Normal from 13 (men), 12 (women), 11 (pregnancy) (WHO)",
  },
  {
    key: "hba1c",
    label: "HbA1c",
    normal: "Under 5.7 normal, 5.7–6.4 prediabetes, 6.5+ diabetes range (ADA)",
  },
  {
    key: "creatinine",
    label: "Serum creatinine",
    normal: "Gives the eGFR (CKD-EPI 2021) when the slip prints none",
    group: "Kidney function and potassium",
  },
  {
    key: "egfr",
    label: "eGFR",
    normal: "Under 60 is kidney disease: 45–59 stage 3a, 30–44 3b, 15–29 stage 4 (KDIGO)",
  },
  {
    key: "potassium",
    label: "Serum potassium",
    normal: "Above 5.0 is high (KDIGO)",
  },
  {
    key: "total_cholesterol",
    label: "Total cholesterol",
    normal: "Under 200 desirable, 240+ high (ATP III)",
    group: "Lipid profile",
  },
  {
    key: "ldl_cholesterol",
    label: "LDL cholesterol",
    normal: "Under 100 optimal, 130–159 borderline, 160+ high (ATP III)",
  },
  {
    key: "hdl_cholesterol",
    label: "HDL cholesterol",
    normal: "Under 40 low (ATP III)",
  },
  {
    key: "triglycerides",
    label: "Triglycerides",
    normal: "Under 150 normal, 200+ high, 500+ very high (ATP III)",
  },
];

const byKey = <V,>(value: (key: LabKey) => V) =>
  Object.fromEntries(BIOMARKERS.map((b) => [b.key, value(b.key)])) as Record<LabKey, V>;

/** Why a typed value is not sent, in the reader's language. */
function problemText(problem: Problem, value: number, unit: string, t: T): string {
  if (problem.kind === "range") {
    const range = t("Enter a value from {min} to {max} {unit}.", { min: problem.min, max: problem.max, unit });
    if (problem.likely === "g_per_l") return `${range} ${t("If the slip prints g/L, divide by 10.")}`;
    if (problem.likely === "ifcc") {
      return `${range} ${t("A value above that may be the IFCC result in mmol/mol; enter the % result.")}`;
    }
    return range;
  }
  const vars = { value, unit, other: problem.other };
  return problem.kind === "low_for_unit"
    ? t("{value} is too low to be in {unit} and fits {other}. Check the unit on the slip.", vars)
    : t("{value} is too high to be in {unit} and fits {other}. Check the unit on the slip.", vars);
}

/** A number field with its unit set inside the box, as on a lab slip. */
function MeasureInput({
  id,
  unit,
  value,
  onChange,
  onBlur,
  required,
  min,
  max,
  step = "any",
  placeholder,
  invalid,
  describedBy,
}: {
  id: string;
  unit: string;
  value: string;
  onChange: (v: string) => void;
  onBlur?: () => void;
  required?: boolean;
  min?: number;
  max?: number;
  step?: string;
  placeholder?: string;
  invalid?: boolean;
  describedBy?: string;
}) {
  // the red mark needs `!` to win over the border in inputClass
  return (
    <div className="relative mt-1.5">
      <input
        id={id}
        className={
          `${inputClass} mt-0! pr-16 ` +
          (invalid ? "border-crit-mark! focus:border-crit-mark! focus:ring-crit-mark/20!" : "")
        }
        type="number"
        inputMode="decimal"
        step={step}
        min={min}
        max={max}
        required={required}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onBlur={onBlur}
        aria-invalid={invalid || undefined}
        aria-describedby={describedBy}
        placeholder={placeholder}
      />
      <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-sm text-ink-muted">
        {unit}
      </span>
    </div>
  );
}

export default function IntakePage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { t } = useT();

  const [patient, setPatient] = useState<Patient | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [weight, setWeight] = useState("");
  const [values, setValues] = useState(() => byKey(() => ""));
  // the unit each number is typed in; the number stays as typed when it
  // changes, since the switch says which unit the slip prints it in
  const [units, setUnits] = useState(() => byKey((key) => LABS[key].unit));
  // a field's check shows once it has been left, or after a submit
  const [touched, setTouched] = useState<Set<string>>(new Set());
  const [checking, setChecking] = useState(false);

  useEffect(() => {
    api.getPatient(id).then(setPatient).catch((e) => setError(e.message));
  }, [id]);

  const touch = (key: LabKey) => setTouched((prev) => (prev.has(key) ? prev : new Set(prev).add(key)));

  const chooseUnit = (key: LabKey, unit: string) => {
    setUnits((prev) => ({ ...prev, [key]: unit }));
    touch(key);
  };

  const problemOf = (key: LabKey) => (values[key] === "" ? null : checkValue(key, Number(values[key]), units[key]));
  const wrong = BIOMARKERS.filter((b) => problemOf(b.key) !== null);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (wrong.length > 0) {
      setChecking(true);
      document.getElementById(wrong[0].key)?.focus();
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const biomarkers = Object.fromEntries(
        BIOMARKERS.filter((b) => values[b.key] !== "").map((b) => [
          b.key,
          toRecord(b.key, Number(values[b.key]), units[b.key]),
        ])
      );
      const assessment = await api.createVisit(id, {
        weight_kg: Number(weight),
        biomarkers,
      });
      router.push(`/doctor/review/${assessment.id}`);
    } catch (err) {
      setError((err as Error).message);
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("New visit")}
        subtitle={t("Enter today's measurements. Leave a field empty if it wasn't measured; the assessment scores only what you enter.")}
        back={{ href: `/doctor/patients/${id}`, label: patient ? patient.name : t("Patient record") }}
      />

      {patient ? (
        <PatientBanner
          name={patient.name}
          id={pid(patient.id)}
          sex={patient.sex}
          age={new Date().getFullYear() - patient.birth_year}
          heightCm={patient.height_cm}
          pregnant={patient.pregnant}
          conditions={patient.conditions}
        injuries={patient.injuries ?? []}
        />
      ) : (
        <Skeleton className="h-20" />
      )}

      {error && <ErrorNote message={error} />}

      <form onSubmit={submit} className="max-w-3xl rounded-xl border border-line bg-surface">
        <div className="border-b border-line px-5 py-4">
          <h2 className="font-display text-lg font-bold leading-7 text-ink">{t("Measurements")}</h2>
        </div>
        <div className="divide-y divide-line">
          <div className="grid gap-x-6 gap-y-1 px-5 py-4 sm:grid-cols-[1fr_12rem] sm:items-center">
            <label htmlFor="weight" className="font-semibold text-ink">
              {t("Weight")} <span className="font-normal text-ink-muted">{t("(required)")}</span>
            </label>
            <MeasureInput
              id="weight"
              unit="kg"
              value={weight}
              onChange={setWeight}
              required
              min={3}
              max={350}
              step="0.1"
            />
          </div>
          {BIOMARKERS.map((b) => {
            const unit = units[b.key];
            const text = values[b.key];
            const value = Number(text);
            const problem = problemOf(b.key);
            const shown = problem !== null && (checking || touched.has(b.key));
            const recordUnit = LABS[b.key].unit;
            const entered = text !== "" && !problem && unit !== recordUnit ? toRecord(b.key, value, unit) : null;
            const choices = unitsOf(b.key);
            const noteId = `${b.key}-note`;
            return (
              <div key={b.key}>
                {b.group && (
                  <h3 className="border-b border-line bg-surface-soft px-5 py-2 text-sm font-semibold text-ink-soft">{t(b.group)}</h3>
                )}
                <div className="grid gap-x-6 gap-y-1 px-5 py-4 sm:grid-cols-[1fr_12rem] sm:items-center">
                  <div>
                    <label htmlFor={b.key} className="font-semibold text-ink">
                      {t(b.label)}
                    </label>
                    <p className="text-sm text-ink-muted">{t(b.normal)}</p>
                  </div>
                  <div>
                    {choices.length > 1 && (
                      <div className="flex justify-end">
                        <span
                          className="inline-flex divide-x divide-line rounded-md border border-line"
                          role="group"
                          aria-label={t("Unit of {test}", { test: t(b.label) })}
                        >
                          {choices.map((choice) => (
                            <button
                              key={choice}
                              type="button"
                              className={unitButton}
                              aria-pressed={unit === choice}
                              onClick={() => chooseUnit(b.key, choice)}
                            >
                              {choice}
                            </button>
                          ))}
                        </span>
                      </div>
                    )}
                    <MeasureInput
                      id={b.key}
                      unit={unit}
                      value={text}
                      onChange={(v) => setValues((prev) => ({ ...prev, [b.key]: v }))}
                      onBlur={() => touch(b.key)}
                      placeholder={t("Not measured")}
                      invalid={shown}
                      describedBy={shown || entered !== null ? noteId : undefined}
                    />
                    {entered !== null && (
                      <p id={noteId} className="mt-1 text-right text-xs text-ink-muted">
                        {t("Entered as {value} {unit}", { value: entered, unit: recordUnit })}
                      </p>
                    )}
                  </div>
                  {shown && problem && (
                    <p id={noteId} className="text-sm text-crit-ink sm:col-span-2">
                      {problemText(problem, value, unit, t)}{" "}
                      {problem.kind !== "range" && (
                        <button type="button" className={linkButton} onClick={() => chooseUnit(b.key, problem.other)}>
                          {t("Switch to {unit}", { unit: problem.other })}
                        </button>
                      )}
                    </p>
                  )}
                </div>
              </div>
            );
          })}
        </div>
        <div className="flex flex-col gap-3 border-t border-line bg-surface-soft px-5 py-4 sm:flex-row sm:items-center sm:justify-between">
          {checking && wrong.length > 0 ? (
            <p role="alert" className="text-sm font-semibold text-crit-ink">
              {t("Some values need checking before the assessment can be created; each has a note under it.")}
            </p>
          ) : (
            <p className="text-sm text-ink-muted">
              {t("The assessment is created instantly and waits for your review. The patient sees nothing until you approve it.")}
            </p>
          )}
          <button type="submit" disabled={saving || !weight} className={`${buttonPrimary} shrink-0`}>
            {saving ? t("Creating assessment…") : t("Create assessment")}
          </button>
        </div>
      </form>
    </div>
  );
}
