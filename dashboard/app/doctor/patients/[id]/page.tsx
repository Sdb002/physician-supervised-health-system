"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, asSignInFields, Patient, Visit } from "@/lib/api";
import { formatDate, localName } from "@/lib/clinical-terms";
import { TRIMESTER_OPTIONS, activityLabel, dietaryRestrictionLabel } from "@/lib/patient-options";
import { bmi, pid } from "@/lib/format";
import { useT } from "@/lib/use-t";
import { IconPlus } from "@/components/icons";
import {
  Card,
  EmptyState,
  ErrorNote,
  Field,
  PageHeader,
  PatientBanner,
  Skeleton,
  buttonPrimary,
  buttonSecondary,
  inputClass,
  linkButton,
} from "@/components/ui";
import { TREND_COLOR_PRIMARY, TREND_COLOR_SECONDARY, TrendPoint } from "@/components/trend-chart";
import { TrendChartCard } from "@/components/trend-chart-card";
import { AdherenceCard } from "@/components/adherence-card";

const BIOMARKER_COLUMNS: { key: string; label: string; unit: string }[] = [
  { key: "fasting_glucose", label: "Glucose", unit: "mg/dL" },
  { key: "systolic_bp", label: "Systolic", unit: "mmHg" },
  { key: "diastolic_bp", label: "Diastolic", unit: "mmHg" },
  { key: "hemoglobin", label: "Hb", unit: "g/dL" },
];

const FITNESS_LEVELS: Record<string, string> = {
  beginner: "Beginner",
  intermediate: "Intermediate",
  advanced: "Advanced",
};

export default function PatientDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [patient, setPatient] = useState<Patient | null>(null);
  const [visits, setVisits] = useState<Visit[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  // what the patient signs in with: an email, a mobile number, or null for no login
  const [accountLogin, setAccountLogin] = useState<string | null>(null);
  const [accountLoaded, setAccountLoaded] = useState(false);
  const [showAccountForm, setShowAccountForm] = useState(false);
  const [accountForm, setAccountForm] = useState({ login: "", password: "" });
  // a temporary password, shown once after a reset
  const [temporary, setTemporary] = useState<string | null>(null);
  const [confirmReset, setConfirmReset] = useState(false);
  const [resetting, setResetting] = useState(false);
  const [accountError, setAccountError] = useState<string | null>(null);
  const [accountSaving, setAccountSaving] = useState(false);
  const { t, n, rich, lang } = useT();
  const router = useRouter();
  const [reissuing, setReissuing] = useState<number | null>(null);

  /* An approved plan from an older engine is rebuilt as a new review; the
   * patient keeps reading the approved one until the new one is approved. */
  const reissue = async (visit: Visit) => {
    setReissuing(visit.id);
    setError(null);
    try {
      const assessment = await api.reissueVisit(id, visit.id);
      router.push(`/doctor/review/${assessment.id}`);
    } catch (err) {
      setError((err as Error).message);
      setReissuing(null);
    }
  };

  useEffect(() => {
    Promise.all([api.getPatient(id), api.listVisits(id), api.getPatientAccount(id)])
      .then(([p, v, a]) => {
        setPatient(p);
        setVisits(v);
        setAccountLogin(a.phone ?? a.email);
        setAccountLoaded(true);
      })
      .catch((e) => setError(e.message));
  }, [id]);

  const createAccount = async (e: React.FormEvent) => {
    e.preventDefault();
    setAccountSaving(true);
    setAccountError(null);
    try {
      const user = await api.createPatientAccount(id, {
        ...asSignInFields(accountForm.login),
        password: accountForm.password,
      });
      setAccountLogin(user.phone ?? user.email);
      setShowAccountForm(false);
    } catch (err) {
      setAccountError((err as Error).message);
    } finally {
      setAccountSaving(false);
    }
  };

  const resetPassword = async () => {
    setResetting(true);
    setAccountError(null);
    try {
      setTemporary((await api.resetPatientPassword(id)).temporary_password);
      setConfirmReset(false);
    } catch (err) {
      setAccountError((err as Error).message);
    } finally {
      setResetting(false);
    }
  };

  if (error) return <ErrorNote message={error} />;
  if (!patient) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-24" />
        <Skeleton className="h-64" />
      </div>
    );
  }

  const age = new Date().getFullYear() - patient.birth_year;
  const latestWeight = visits?.[0]?.weight_kg;

  const chronological = visits ? [...visits].reverse() : [];
  const trendPoints: TrendPoint[] = chronological.map((v) => ({
    date: formatDate(v.created_at, lang, false),
    values: {
      weight: v.weight_kg,
      bmi: Math.round(bmi(v.weight_kg, patient.height_cm) * 10) / 10,
      systolic: v.biomarkers.systolic_bp,
      diastolic: v.biomarkers.diastolic_bp,
    },
  }));

  return (
    <div className="space-y-6">
      <PageHeader title={t("Patient record")} back={{ href: "/doctor/patients", label: t("Patients") }} />

      <PatientBanner
        name={patient.name}
        id={pid(patient.id)}
        sex={patient.sex}
        age={age}
        heightCm={patient.height_cm}
        weightKg={latestWeight}
        pregnant={patient.pregnant}
        conditions={patient.conditions}
        injuries={patient.injuries ?? []}
        action={
          <Link href={`/doctor/patients/${patient.id}/intake`} className={buttonPrimary}>
            <IconPlus className="h-4 w-4" /> {t("New visit")}
          </Link>
        }
      />

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <Card
            title={t("Visits")}
            description={t("Newest first. Open a visit's report to read or print it.")}
            flush={visits !== null && visits.length > 0}
          >
            {visits === null ? (
              <Skeleton className="h-24" />
            ) : visits.length === 0 ? (
              <EmptyState
                title={t("No visits yet")}
                hint={t("Start an intake to record measurements and generate an assessment.")}
                inset
                action={
                  <Link href={`/doctor/patients/${patient.id}/intake`} className={buttonPrimary}>
                    {t("Start intake")}
                  </Link>
                }
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full min-w-xl text-left text-sm">
                  <thead className="border-b border-line bg-surface-soft text-ink-muted">
                    <tr>
                      <th scope="col" className="px-5 py-2.5 font-semibold">{t("Date")}</th>
                      <th scope="col" className="px-3 py-2.5 text-right font-semibold">{t("Weight")}</th>
                      {BIOMARKER_COLUMNS.map((c) => (
                        <th key={c.key} scope="col" className="px-3 py-2.5 text-right font-semibold">
                          {t(c.label)}
                          <span className="block text-xs font-normal">{c.unit}</span>
                        </th>
                      ))}
                      <th scope="col" className="px-5 py-2.5"><span className="sr-only">{t("Report")}</span></th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-line">
                    {visits.map((v) => (
                      <tr key={v.id} className="hover:bg-surface-soft">
                        <td className="whitespace-nowrap px-5 py-3 font-semibold text-ink">
                          {formatDate(v.created_at, lang)}
                          {v.reissue_of_visit_id != null && (
                            <span className="block text-xs font-normal text-ink-muted">
                              {t("Rebuilt on a newer engine")}
                            </span>
                          )}
                        </td>
                        <td className="px-3 py-3 text-right">{t("{value} kg", { value: v.weight_kg })}</td>
                        {BIOMARKER_COLUMNS.map((c) => (
                          <td key={c.key} className="px-3 py-3 text-right">
                            {v.biomarkers[c.key] != null ? n(v.biomarkers[c.key]) : <span className="text-ink-muted">—</span>}
                          </td>
                        ))}
                        <td className="whitespace-nowrap px-5 py-3 text-right">
                          <Link href={`/doctor/reports/${v.id}`} className={linkButton}>
                            {t("Report")}
                          </Link>
                          {v.can_reissue && (
                            <button
                              type="button"
                              className={`${linkButton} ml-3`}
                              disabled={reissuing !== null}
                              title={t("Made by engine {version}. Rebuilds the plan from this visit's values for a new review; the patient keeps this report until you approve the new one.", { version: v.engine_version ?? "" })}
                              onClick={() => reissue(v)}
                            >
                              {reissuing === v.id ? t("Rebuilding…") : t("Rebuild on current engine")}
                            </button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>

          {visits !== null && visits.length > 1 && (
            <div className="grid gap-4 sm:grid-cols-3">
              <TrendChartCard
                title={t("Weight")}
                unit="kg"
                series={[{ key: "weight", label: t("Weight"), color: TREND_COLOR_PRIMARY }]}
                points={trendPoints}
                emptyHint={t("Appears after a second visit.")}
              />
              <TrendChartCard
                title={t("BMI")}
                series={[{ key: "bmi", label: t("BMI"), color: TREND_COLOR_PRIMARY }]}
                points={trendPoints}
                emptyHint={t("Appears after a second visit.")}
              />
              <TrendChartCard
                title={t("Blood pressure")}
                unit="mmHg"
                series={[
                  { key: "systolic", label: t("Systolic"), color: TREND_COLOR_PRIMARY },
                  { key: "diastolic", label: t("Diastolic"), color: TREND_COLOR_SECONDARY },
                ]}
                points={trendPoints}
                emptyHint={t("Appears once recorded at two or more visits.")}
              />
            </div>
          )}
        </div>

        <div className="space-y-6">
          <AdherenceCard patientId={patient.id} />

          <Card title={t("Patient login")}>
            {!accountLoaded ? (
              <Skeleton className="h-12" />
            ) : accountLogin ? (
              <div className="space-y-3">
                <p className="text-sm text-ink-soft">
                  {rich("Signs in as {email} to read approved reports.", {
                    email: <strong className="break-all font-semibold text-ink">{accountLogin}</strong>,
                  })}
                </p>
                {accountError && <ErrorNote message={accountError} />}
                {temporary ? (
                  <div className="rounded-lg border border-clinical/40 bg-clinical-tint p-3 text-sm">
                    <p className="font-semibold text-ink">{t("Temporary password")}</p>
                    <p className="mt-1 select-all font-mono text-lg font-bold tracking-wide text-ink">{temporary}</p>
                    <p className="mt-1 text-ink-soft">
                      {t("Give it to the patient now: it is not shown again. They choose their own when they sign in, and any phone still signed in is signed out.")}
                    </p>
                  </div>
                ) : confirmReset ? (
                  <div className="space-y-2">
                    <p className="text-sm text-ink-soft">
                      {t("The patient's password stops working and they are signed out everywhere. You get a temporary password to give them.")}
                    </p>
                    <div className="flex flex-wrap gap-2">
                      <button className={buttonPrimary} disabled={resetting} onClick={resetPassword}>
                        {resetting ? t("Resetting…") : t("Reset password")}
                      </button>
                      <button className={buttonSecondary} onClick={() => setConfirmReset(false)}>
                        {t("Cancel")}
                      </button>
                    </div>
                  </div>
                ) : (
                  <button className={buttonSecondary} onClick={() => setConfirmReset(true)}>
                    {t("Forgot password? Reset it")}
                  </button>
                )}
              </div>
            ) : showAccountForm ? (
              <form onSubmit={createAccount} className="space-y-4">
                {accountError && <ErrorNote message={accountError} />}
                <Field label={t("Patient's mobile number or email")}>
                  <input
                    className={inputClass}
                    type="text"
                    required
                    autoComplete="off"
                    autoCapitalize="none"
                    spellCheck={false}
                    value={accountForm.login}
                    onChange={(e) => setAccountForm((a) => ({ ...a, login: e.target.value }))}
                    placeholder={t("01712 345678 or patient@example.com")}
                  />
                </Field>
                <Field label={t("Temporary password")} hint={t("At least 8 characters. Give it to the patient.")}>
                  <input
                    className={inputClass}
                    type="text"
                    required
                    minLength={8}
                    autoComplete="off"
                    value={accountForm.password}
                    onChange={(e) => setAccountForm((a) => ({ ...a, password: e.target.value }))}
                  />
                </Field>
                <div className="flex gap-2">
                  <button type="submit" disabled={accountSaving} className={buttonPrimary}>
                    {accountSaving ? t("Creating…") : t("Create login")}
                  </button>
                  <button
                    type="button"
                    className={buttonSecondary}
                    onClick={() => {
                      setShowAccountForm(false);
                      setAccountError(null);
                    }}
                  >
                    {t("Cancel")}
                  </button>
                </div>
              </form>
            ) : (
              <div className="space-y-3">
                <p className="text-sm text-ink-soft">
                  {t("No login yet, so this patient can't read their reports online.")}
                </p>
                <button className={buttonSecondary} onClick={() => setShowAccountForm(true)}>
                  {t("Create login")}
                </button>
              </div>
            )}
          </Card>

          {patient.notes && (
            <Card title={t("Notes")}>
              <p className="whitespace-pre-wrap text-sm text-ink-soft">{patient.notes}</p>
            </Card>
          )}

          <Card
            title={t("Profile")}
            action={
              <Link href={`/doctor/patients/${patient.id}/edit`} className={linkButton}>
                {t("Edit")}
              </Link>
            }
          >
            <dl className="space-y-2.5 text-sm">
              <div className="flex justify-between gap-4">
                <dt className="text-ink-muted">{t("Year of birth")}</dt>
                <dd className="font-semibold text-ink">{n(patient.birth_year)}</dd>
              </div>
              {patient.pregnant && (
                <div className="flex justify-between gap-4">
                  <dt className="text-ink-muted">{t("Trimester")}</dt>
                  <dd className="text-right font-semibold text-ink">
                    {t(
                      TRIMESTER_OPTIONS.find((o) => o.key === String(patient.pregnancy_trimester))?.label ??
                        "Not recorded"
                    )}
                  </dd>
                </div>
              )}
              <div className="flex justify-between gap-4">
                <dt className="text-ink-muted">{t("Daily activity")}</dt>
                <dd className="font-semibold text-ink">{t(activityLabel(patient.activity_level))}</dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-ink-muted">{t("Fitness level")}</dt>
                <dd className="font-semibold text-ink">{t(FITNESS_LEVELS[patient.fitness_level] ?? patient.fitness_level)}</dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-ink-muted">{t("Does not eat")}</dt>
                <dd className="text-right font-semibold text-ink">
                  {patient.dietary_restrictions.length + (patient.excluded_foods ?? []).length
                    ? [
                        ...patient.dietary_restrictions.map((key) => t(dietaryRestrictionLabel(key))),
                        ...(patient.excluded_foods ?? []).map((food) => localName(food, lang)),
                      ].join(", ")
                    : t("No restrictions")}
                </dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-ink-muted">{t("Registered")}</dt>
                <dd className="font-semibold text-ink">{formatDate(patient.created_at, lang)}</dd>
              </div>
            </dl>
          </Card>
        </div>
      </div>
    </div>
  );
}
