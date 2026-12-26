"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { ExcludedFood, api, asSignInFields } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { AuthLayout } from "@/components/auth-layout";
import { CONDITION_OPTIONS_PLAIN, DIETARY_RESTRICTION_OPTIONS, INJURY_OPTIONS } from "@/lib/patient-options";
import { ActivityField, HeightField, OptionChecks, PregnancyFields, choiceRow } from "@/components/patient-fields";
import { ExcludedFoodsField, excludedFoodPicks } from "@/components/excluded-foods";
import { ErrorNote, Field, buttonPrimary, inputClass } from "@/components/ui";
import { useT } from "@/lib/use-t";

const legendClass = "text-base font-semibold text-ink";

export default function PatientRegisterPage() {
  const router = useRouter();
  const { signIn } = useAuth();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const { t } = useT();
  const [form, setForm] = useState({
    name: "",
    // a mobile number or an email address: many patients have no email
    login: "",
    password: "",
    sex: "female" as "male" | "female",
    birth_year: 1990,
    height_cm: 160,
    pregnant: false,
    pregnancy_trimester: null as number | null,
    conditions: [] as string[],
    dietary_restrictions: [] as string[],
    excluded_foods: [] as ExcludedFood[],
    fitness_level: "beginner",
    activity_level: null as string | null,
    injuries: [] as string[],
  });

  const set = (key: string, value: unknown) => setForm((f) => ({ ...f, [key]: value }));

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api.register({
        name: form.name,
        ...asSignInFields(form.login),
        password: form.password,
        role: "patient",
        profile: {
          sex: form.sex,
          birth_year: form.birth_year,
          height_cm: form.height_cm,
          pregnant: form.sex === "female" ? form.pregnant : false,
          pregnancy_trimester: form.sex === "female" ? form.pregnancy_trimester : null,
          conditions: form.conditions,
          dietary_restrictions: form.dietary_restrictions,
          excluded_foods: excludedFoodPicks(form.excluded_foods),
          fitness_level: form.fitness_level,
          activity_level: form.activity_level,
          injuries: form.injuries,
        },
      });
      const session = await api.login({ login: form.login, password: form.password });
      signIn(session);
      router.replace("/patient");
    } catch (err) {
      setError((err as Error).message);
      setBusy(false);
    }
  };

  return (
    <AuthLayout
      wide
      title={t("Create your patient account")}
      subtitle={t("Your doctor uses these details at your visits. You see a plan only after your doctor approves it.")}
      footer={
        <>
          {t("Already have an account?")}{" "}
          <Link href="/login/patient" className="font-semibold text-clinical hover:underline">
            {t("Sign in")}
          </Link>
        </>
      }
    >
      <form onSubmit={submit} className="space-y-7">
        {error && <ErrorNote message={error} />}

        <fieldset className="space-y-4">
          <legend className={legendClass}>{t("Your account")}</legend>
          <Field label={t("Full name")}>
            <input
              className={inputClass}
              required
              autoComplete="name"
              value={form.name}
              onChange={(e) => set("name", e.target.value)}
              placeholder={t("e.g. Ayesha Rahman")}
            />
          </Field>
          <Field
            label={t("Mobile number or email")}
            hint={t("You sign in with this. A mobile number is enough if you have no email.")}
          >
            <input
              className={inputClass}
              type="text"
              required
              autoComplete="username"
              autoCapitalize="none"
              spellCheck={false}
              value={form.login}
              onChange={(e) => set("login", e.target.value)}
              placeholder={t("01712 345678 or you@example.com")}
            />
          </Field>
          <Field label={t("Password")} hint={t("At least 8 characters.")}>
            <input
              className={inputClass}
              type="password"
              required
              minLength={8}
              autoComplete="new-password"
              value={form.password}
              onChange={(e) => set("password", e.target.value)}
            />
          </Field>
        </fieldset>

        <fieldset className="space-y-4 border-t border-line pt-6">
          <legend className={`${legendClass} float-left mb-4 w-full`}>{t("About you")}</legend>
          <div className="clear-both" role="radiogroup" aria-label={t("Sex")}>
            <span className="text-sm font-semibold text-ink-strong">{t("Sex")}</span>
            <div className="mt-1.5 grid grid-cols-2 gap-2">
              {(["female", "male"] as const).map((s) => (
                <label key={s} className={choiceRow}>
                  <input
                    type="radio"
                    name="sex"
                    className="h-4 w-4 accent-clinical"
                    checked={form.sex === s}
                    onChange={() => set("sex", s)}
                  />
                  {s === "female" ? t("Female") : t("Male")}
                </label>
              ))}
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <Field label={t("Year of birth")}>
              <input
                className={inputClass}
                type="number"
                inputMode="numeric"
                min={1900}
                max={new Date().getFullYear()}
                required
                value={form.birth_year}
                onChange={(e) => set("birth_year", Number(e.target.value))}
              />
            </Field>
            <HeightField value={form.height_cm} onChange={(cm) => set("height_cm", cm)} defaultUnit="ftin" />
          </div>
          <ActivityField
            value={form.activity_level}
            onChange={(level) => set("activity_level", level)}
            label={t("What is a usual day like?")}
            hint={t("Used to work out how much energy your meals should give you.")}
            notRecorded={t("I'm not sure")}
          />
          <Field label={t("How used to exercise are you?")} hint={t("Used to set a safe starting point for exercise.")}>
            <select
              className={inputClass}
              value={form.fitness_level}
              onChange={(e) => set("fitness_level", e.target.value)}
            >
              <option value="beginner">{t("I rarely exercise")}</option>
              <option value="intermediate">{t("I exercise some weeks")}</option>
              <option value="advanced">{t("I exercise most days")}</option>
            </select>
          </Field>
          {form.sex === "female" && (
            <PregnancyFields
              pregnant={form.pregnant}
              trimester={form.pregnancy_trimester}
              onChange={(next) => setForm((f) => ({ ...f, ...next }))}
              label={t("I am currently pregnant")}
              trimesterLabel={t("Which trimester?")}
              notRecorded={t("I'm not sure")}
            />
          )}
        </fieldset>

        <fieldset className="border-t border-line pt-6">
          <legend className={`${legendClass} float-left w-full`}>{t("Conditions a doctor has diagnosed")}</legend>
          <p className="clear-both pt-1 text-sm text-ink-muted">{t("Tick any that apply. Leave all unticked if none.")}</p>
          <div className="mt-3">
            <OptionChecks
              options={CONDITION_OPTIONS_PLAIN}
              value={form.conditions}
              onChange={(conditions) => set("conditions", conditions)}
            />
          </div>
        </fieldset>

        <fieldset className="border-t border-line pt-6">
          <legend className={`${legendClass} float-left w-full`}>{t("Where you have an injury or pain now")}</legend>
          <p className="clear-both pt-1 text-sm text-ink-muted">
            {t("Exercises that could hurt it are left out of your plan. Leave all unticked if none.")}
          </p>
          <div className="mt-3">
            <OptionChecks
              options={INJURY_OPTIONS}
              value={form.injuries}
              onChange={(injuries) => set("injuries", injuries)}
            />
          </div>
        </fieldset>

        <fieldset className="border-t border-line pt-6">
          <legend className={`${legendClass} float-left w-full`}>{t("Food you do not eat")}</legend>
          <p className="clear-both pt-1 text-sm text-ink-muted">
            {t("For faith, choice or allergy. Your meal plan will leave these out. Leave all unticked if none.")}
          </p>
          <div className="mt-3">
            <OptionChecks
              options={DIETARY_RESTRICTION_OPTIONS}
              value={form.dietary_restrictions}
              onChange={(restrictions) => set("dietary_restrictions", restrictions)}
            />
          </div>
          <p className="pt-5 text-sm font-semibold text-ink-strong">{t("Any other food or dish you do not eat")}</p>
          <p className="pt-1 text-sm text-ink-muted">
            {t("Search for it and pick it from the list. It is left out however it is cooked, with every dish that uses it.")}
          </p>
          <div className="mt-3">
            <ExcludedFoodsField
              value={form.excluded_foods}
              onChange={(foods) => set("excluded_foods", foods)}
              label={t("Search a food or dish you do not eat")}
            />
          </div>
        </fieldset>

        <button type="submit" disabled={busy} className={`${buttonPrimary} w-full`}>
          {busy ? t("Creating account…") : t("Create account")}
        </button>
      </form>
    </AuthLayout>
  );
}
