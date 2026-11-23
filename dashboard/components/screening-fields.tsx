"use client";

import type { ExerciseScreeningRecord, RamadanRecord } from "@/lib/api";
import {
  RAMADAN_PREGNANCY_ANSWERS,
  RAMADAN_QUESTIONS,
  SYMPTOM_OPTIONS,
} from "@/lib/patient-options";
import { OptionChecks, choiceRow } from "@/components/patient-fields";
import { Field, checkboxClass, inputClass } from "@/components/ui";
import { useT } from "@/lib/use-t";

/* Two parts of the patient record the engine reads since 0.15.0: the ACSM
 * 2015 pre-exercise screening and, for a patient with diabetes, the IDF-DAR
 * 2021 Ramadan answers. The engine works out what they mean
 * (src/lifestyle/screening.py, src/clinical/ramadan.py); the forms only
 * record the answers. */

export const EMPTY_SCREENING: ExerciseScreeningRecord = {
  exercises_regularly: null,
  cardiovascular_disease: null,
  symptoms: [],
};

/** Yes, No, or not asked (null). */
function TriState({
  label,
  hint,
  value,
  onChange,
}: {
  label: string;
  hint?: string;
  value: boolean | null;
  onChange: (next: boolean | null) => void;
}) {
  const { t } = useT();
  return (
    <Field label={label} hint={hint}>
      <select
        className={inputClass}
        value={value === null ? "" : value ? "yes" : "no"}
        onChange={(e) => onChange(e.target.value === "" ? null : e.target.value === "yes")}
      >
        <option value="">{t("Not asked")}</option>
        <option value="yes">{t("Yes")}</option>
        <option value="no">{t("No")}</option>
      </select>
    </Field>
  );
}

/** The ACSM questions. `value` null = the screening has not been done: the
 * review screen then asks for it. */
export function ExerciseScreeningFields({
  value,
  onChange,
}: {
  value: ExerciseScreeningRecord | null;
  onChange: (next: ExerciseScreeningRecord | null) => void;
}) {
  const { t } = useT();
  const record = value ?? EMPTY_SCREENING;
  return (
    <div className="space-y-4">
      <label className={choiceRow}>
        <input
          type="checkbox"
          className={checkboxClass}
          checked={value !== null}
          onChange={(e) => onChange(e.target.checked ? EMPTY_SCREENING : null)}
        />
        <span>
          {t("Screening done")}
          <span className="block text-xs text-ink-muted">
            {t("With known heart, kidney or diabetic disease and no regular exercise, or with any symptom below, the plan starts light and you are asked to clear it.")}
          </span>
        </span>
      </label>
      {value !== null && (
        <>
          <div className="grid gap-4 sm:grid-cols-2">
            <TriState
              label={t("Exercises regularly")}
              hint={t("At least 30 minutes of moderate exercise on 3 days a week, for the last 3 months.")}
              value={record.exercises_regularly}
              onChange={(exercises_regularly) => onChange({ ...record, exercises_regularly })}
            />
            <TriState
              label={t("Known heart or blood-vessel disease")}
              hint={t("Heart disease, stroke or disease of the leg arteries. Diabetes and kidney disease are read from the record.")}
              value={record.cardiovascular_disease}
              onChange={(cardiovascular_disease) => onChange({ ...record, cardiovascular_disease })}
            />
          </div>
          <fieldset>
            <legend className="mb-1.5 text-sm font-semibold text-ink-strong">
              {t("Symptoms, at rest or during activity")}
            </legend>
            <OptionChecks
              options={SYMPTOM_OPTIONS}
              value={record.symptoms}
              onChange={(symptoms) => onChange({ ...record, symptoms })}
            />
          </fieldset>
        </>
      )}
    </div>
  );
}

/** Whether the patient will fast in Ramadan and, if so, the IDF-DAR
 * answers. Unanswered questions count nothing and the review screen lists
 * them, so the score is then the least the patient could have. */
export function RamadanFields({
  value,
  onChange,
  pregnant,
}: {
  value: RamadanRecord | null;
  onChange: (next: RamadanRecord | null) => void;
  pregnant: boolean;
}) {
  const { t } = useT();
  const fasting = value?.fasting ?? false;
  return (
    <div className="space-y-4">
      <label className={choiceRow}>
        <input
          type="checkbox"
          className={checkboxClass}
          checked={fasting}
          onChange={(e) => onChange(e.target.checked ? { ...(value ?? {}), fasting: true } : null)}
        />
        <span>
          {t("Will fast in Ramadan")}
          <span className="block text-xs text-ink-muted">
            {t("For a patient with diabetes the review screen gives the IDF-DAR 2021 risk score and its advice. The meal plan is not changed.")}
          </span>
        </span>
      </label>
      {fasting && value && (
        <div className="grid gap-4 sm:grid-cols-2">
          {RAMADAN_QUESTIONS.map((question) => (
            <Field key={question.key} label={t(question.label)}>
              <select
                className={inputClass}
                value={(value[question.key as keyof RamadanRecord] as string | null | undefined) ?? ""}
                onChange={(e) => onChange({ ...value, [question.key]: e.target.value || null })}
              >
                <option value="">{t("Not asked")}</option>
                {question.answers.map((answer) => (
                  <option key={answer.key} value={answer.key}>{t(answer.label)}</option>
                ))}
              </select>
            </Field>
          ))}
          {pregnant && (
            <Field label={t("Pregnancy: glucose within targets")}>
              <select
                className={inputClass}
                value={value.pregnancy ?? ""}
                onChange={(e) => onChange({ ...value, pregnancy: e.target.value || null })}
              >
                <option value="">{t("Not asked")}</option>
                {RAMADAN_PREGNANCY_ANSWERS.map((answer) => (
                  <option key={answer.key} value={answer.key}>{t(answer.label)}</option>
                ))}
              </select>
            </Field>
          )}
        </div>
      )}
    </div>
  );
}
