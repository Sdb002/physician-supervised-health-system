"use client";

import { useId, useState } from "react";
import { ACTIVITY_OPTIONS, INJURY_OPTIONS, Option, TRIMESTER_OPTIONS } from "@/lib/patient-options";
import { Field, checkboxClass, inputClass, unitButton } from "@/components/ui";
import { centimetres, feetAndInches } from "@/lib/height";
import { useT } from "@/lib/use-t";

/** Height in centimetres or in feet and inches, the way most people in
 * Bangladesh know theirs. The record always keeps centimetres. */
export function HeightField({
  value,
  onChange,
  defaultUnit = "cm",
}: {
  value: number;
  onChange: (cm: number) => void;
  defaultUnit?: "cm" | "ftin";
}) {
  const { t } = useT();
  const id = useId();
  const [unit, setUnit] = useState(defaultUnit);
  // typed text is kept as typed: rebuilt from centimetres, "5" then "5." would jump
  const [parts, setParts] = useState(() => {
    const { feet, inches } = feetAndInches(value);
    return { feet: String(feet), inches: String(inches) };
  });

  const setPart = (part: "feet" | "inches", text: string) => {
    const next = { ...parts, [part]: text };
    setParts(next);
    const feet = Number(next.feet);
    if (next.feet !== "" && Number.isFinite(feet)) onChange(centimetres(feet, Number(next.inches) || 0));
  };

  const switchTo = (next: "cm" | "ftin") => {
    if (next === "ftin" && value > 0) {
      const { feet, inches } = feetAndInches(value);
      setParts({ feet: String(feet), inches: String(inches) });
    }
    setUnit(next);
  };

  const unitIn = (text: string) => (
    <span className="pointer-events-none absolute inset-y-0 right-3 flex items-center text-sm text-ink-muted">
      {text}
    </span>
  );

  return (
    <div role="group" aria-labelledby={`${id}-label`}>
      <div className="flex items-center justify-between gap-2">
        <span id={`${id}-label`} className="text-sm font-semibold text-ink-strong">
          {t("Height")}
        </span>
        <span className="inline-flex divide-x divide-line rounded-md border border-line" role="group" aria-label={t("Height unit")}>
          <button type="button" className={unitButton} aria-pressed={unit === "ftin"} onClick={() => switchTo("ftin")}>
            {t("ft, in")}
          </button>
          <button type="button" className={unitButton} aria-pressed={unit === "cm"} onClick={() => switchTo("cm")}>
            {t("cm")}
          </button>
        </span>
      </div>
      {unit === "cm" ? (
        <div className="relative">
          <input
            className={`${inputClass} pr-12`}
            type="number"
            inputMode="decimal"
            min={80}
            max={230}
            step="0.5"
            required
            aria-label={t("Height in centimetres")}
            value={value || ""}
            onChange={(e) => onChange(Number(e.target.value))}
          />
          {unitIn(t("cm"))}
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-2">
          <div className="relative">
            <input
              className={`${inputClass} pr-10`}
              type="number"
              inputMode="numeric"
              min={2}
              max={7}
              step="1"
              required
              aria-label={t("Feet")}
              value={parts.feet}
              onChange={(e) => setPart("feet", e.target.value)}
            />
            {unitIn(t("ft"))}
          </div>
          <div className="relative">
            <input
              className={`${inputClass} pr-10`}
              type="number"
              inputMode="decimal"
              min={0}
              max={11.5}
              step="0.5"
              aria-label={t("Inches")}
              value={parts.inches}
              onChange={(e) => setPart("inches", e.target.value)}
            />
            {unitIn(t("in"))}
          </div>
        </div>
      )}
    </div>
  );
}

/* The parts of a patient record every patient form asks for the same way:
 * the staff's new-patient and edit forms, and the patient's own registration. */

/** A row-sized checkbox target: the whole row toggles, not just the 16px box. */
export const choiceRow =
  "flex cursor-pointer items-center gap-3 rounded-lg border border-line px-3 py-2.5 text-sm text-ink-strong " +
  "has-[:checked]:border-clinical has-[:checked]:bg-clinical-tint hover:bg-surface-soft";

/** Tick boxes over a list of keys: conditions, dietary restrictions. */
export function OptionChecks({
  options,
  value,
  onChange,
}: {
  options: Option[];
  value: string[];
  onChange: (next: string[]) => void;
}) {
  const { t } = useT();
  return (
    <div className="grid gap-2 sm:grid-cols-2">
      {options.map((o) => (
        <label key={o.key} className={choiceRow}>
          <input
            type="checkbox"
            className={checkboxClass}
            checked={value.includes(o.key)}
            onChange={(e) => onChange(e.target.checked ? [...value, o.key] : value.filter((x) => x !== o.key))}
          />
          <span>
            {t(o.label)}
            {o.hint && <span className="block text-xs text-ink-muted">{t(o.hint)}</span>}
          </span>
        </label>
      ))}
    </div>
  );
}

/** The body regions with a current injury or pain (engine 0.16.0): the
 * exercise gate leaves out what the dataset rates "avoid" with an injury
 * there; what it rates "modify" starts in its easier version. */
export function InjuryField({ value, onChange }: { value: string[]; onChange: (next: string[]) => void }) {
  const { t } = useT();
  return (
    <fieldset>
      <legend className="text-sm font-semibold text-ink-strong">{t("Injury or pain now")}</legend>
      <p className="mb-1.5 text-xs text-ink-muted">
        {t("Exercises the exercise dataset rates unsafe with an injury there leave the plan; those it allows with care start in their easier version.")}
      </p>
      <OptionChecks options={INJURY_OPTIONS} value={value} onChange={onChange} />
    </fieldset>
  );
}

/** Pregnancy and, once ticked, the trimester: the trimester sets the extra
 * energy the plan adds, and none is added while it is not recorded. */
export function PregnancyFields({
  pregnant,
  trimester,
  onChange,
  label,
  hint,
  trimesterLabel,
  notRecorded,
}: {
  pregnant: boolean;
  trimester: number | null;
  onChange: (next: { pregnant: boolean; pregnancy_trimester: number | null }) => void;
  label: string;
  hint?: string;
  trimesterLabel?: string;
  notRecorded?: string;
}) {
  const { t } = useT();
  return (
    <div className="space-y-3">
      <label className={choiceRow}>
        <input
          type="checkbox"
          className={checkboxClass}
          checked={pregnant}
          onChange={(e) =>
            onChange({ pregnant: e.target.checked, pregnancy_trimester: e.target.checked ? trimester : null })
          }
        />
        <span>
          {label}
          {hint && <span className="block text-xs text-ink-muted">{hint}</span>}
        </span>
      </label>
      {pregnant && (
        <Field
          label={trimesterLabel ?? t("Trimester")}
          hint={t("Sets the extra energy the plan adds; none is added until it is recorded.")}
        >
          <select
            className={inputClass}
            value={trimester ?? ""}
            onChange={(e) =>
              onChange({ pregnant, pregnancy_trimester: e.target.value ? Number(e.target.value) : null })
            }
          >
            <option value="">{notRecorded ?? t("Not recorded")}</option>
            {TRIMESTER_OPTIONS.map((o) => (
              <option key={o.key} value={o.key}>{t(o.label)}</option>
            ))}
          </select>
        </Field>
      )}
    </div>
  );
}

/** A usual day's activity, for the energy target. */
export function ActivityField({
  value,
  onChange,
  label,
  hint,
  notRecorded,
}: {
  value: string | null;
  onChange: (next: string | null) => void;
  label?: string;
  hint?: string;
  notRecorded?: string;
}) {
  const { t } = useT();
  return (
    <Field
      label={label ?? t("Daily activity")}
      hint={hint ?? t("Sets the energy target. Left unrecorded, light activity is assumed and the report says so.")}
    >
      <select className={inputClass} value={value ?? ""} onChange={(e) => onChange(e.target.value || null)}>
        <option value="">{notRecorded ?? t("Not recorded")}</option>
        {ACTIVITY_OPTIONS.map((o) => (
          <option key={o.key} value={o.key}>
            {t(o.label)}: {t(o.hint ?? "")}
          </option>
        ))}
      </select>
    </Field>
  );
}
