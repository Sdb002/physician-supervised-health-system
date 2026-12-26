"use client";

import { useEffect, useMemo, useState } from "react";
import { api, Patient, User } from "@/lib/api";
import { conditionName, formatDate } from "@/lib/clinical-terms";
import { pid } from "@/lib/format";
import { useT } from "@/lib/use-t";
import { IconHeartPulse } from "@/components/icons";
import {
  Avatar,
  Badge,
  EmptyState,
  ErrorNote,
  PageHeader,
  SearchInput,
  Skeleton,
} from "@/components/ui";

interface Row {
  patient: Patient;
  account_email: string | null;
  account_phone?: string | null;
}

export default function AdminPatientsPage() {
  const [rows, setRows] = useState<Row[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const { t, n, lang } = useT();

  const [doctors, setDoctors] = useState<User[]>([]);
  const [assignError, setAssignError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.adminPatients(), api.adminDoctors("active")])
      .then(([patients, active]) => {
        setRows(patients);
        setDoctors(active);
      })
      .catch((e) => setError(e.message));
  }, []);

  const assign = async (patientId: number, doctorId: number | null) => {
    setAssignError(null);
    try {
      const patient = await api.adminAssignDoctor(patientId, doctorId);
      setRows((list) => (list ?? []).map((row) => (row.patient.id === patientId ? { ...row, patient } : row)));
    } catch (err) {
      setAssignError((err as Error).message);
    }
  };

  const visible = useMemo(() => {
    if (rows === null) return null;
    const q = query.trim().toLowerCase();
    if (!q) return rows;
    return rows.filter(({ patient, account_email, account_phone }) =>
      [patient.name, account_email ?? "", account_phone ?? "", pid(patient.id), String(patient.id),
       ...patient.conditions]
        .join(" ")
        .toLowerCase()
        .includes(q)
    );
  }, [rows, query]);

  if (error) return <ErrorNote message={error} />;

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("Patients")}
        subtitle={rows ? t("{count} registered patients", { count: rows.length }) : undefined}
        action={
          <SearchInput
            value={query}
            onChange={setQuery}
            placeholder={t("Search name, PID, email")}
          />
        }
      />

      {assignError && <ErrorNote message={assignError} />}

      {visible === null ? (
        <Skeleton className="h-48" />
      ) : visible.length === 0 ? (
        <EmptyState
          title={query ? t("No patients match your search") : t("No patients yet")}
          hint={query ? t("Try a different name, PID, or email.") : undefined}
          icon={<IconHeartPulse className="h-5 w-5" />}
        />
      ) : (
        <div className="overflow-x-auto rounded-xl border border-line bg-surface">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-line bg-surface-soft text-ink-muted">
              <tr>
                <th scope="col" className="px-5 py-3 font-semibold">{t("Patient")}</th>
                <th scope="col" className="px-4 py-3 font-semibold">{t("Sex, age")}</th>
                <th scope="col" className="px-4 py-3 font-semibold">{t("Conditions")}</th>
                <th scope="col" className="px-4 py-3 font-semibold">{t("Doctor")}</th>
                <th scope="col" className="px-4 py-3 font-semibold">{t("Login")}</th>
                <th scope="col" className="px-4 py-3 font-semibold">{t("Registered")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {visible.map(({ patient, account_email, account_phone }) => (
                <tr key={patient.id} className="hover:bg-surface-soft">
                  <td className="px-5 py-3">
                    <div className="flex items-center gap-3">
                      <Avatar name={patient.name} />
                      <span>
                        <span className="block font-semibold text-ink">{patient.name}</span>
                        <span className="block text-ink-muted">{pid(patient.id)}</span>
                      </span>
                    </div>
                  </td>
                  <td className="px-4 py-3 text-ink-soft">
                    {t(patient.sex === "male" ? "Male" : "Female")}, {n(new Date().getFullYear() - patient.birth_year)}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap gap-1.5">
                      {patient.pregnant && <Badge kind="flag">{t("Pregnant")}</Badge>}
                      {patient.conditions.length === 0 && !patient.pregnant ? (
                        <span className="text-ink-muted">{t("None")}</span>
                      ) : (
                        patient.conditions.map((c) => (
                          <Badge key={c} kind="condition">
                            {conditionName(c, lang)}
                          </Badge>
                        ))
                      )}
                    </div>
                  </td>
                  <td className="px-4 py-3">
                    <select
                      aria-label={t("Doctor for {name}", { name: patient.name })}
                      className="max-w-48 rounded-lg border border-field bg-surface px-2 py-1.5 text-sm text-ink focus:border-clinical focus:outline-none focus:ring-2 focus:ring-clinical/20"
                      value={patient.doctor_id ?? ""}
                      onChange={(e) => assign(patient.id, e.target.value ? Number(e.target.value) : null)}
                    >
                      <option value="">{t("No doctor yet")}</option>
                      {doctors.map((d) => (
                        <option key={d.id} value={d.id}>{d.name}</option>
                      ))}
                      {/* a doctor who is no longer active still shows as the current one */}
                      {patient.doctor_id != null && !doctors.some((d) => d.id === patient.doctor_id) && (
                        <option value={patient.doctor_id}>{t("Doctor no longer active")}</option>
                      )}
                    </select>
                  </td>
                  <td className="px-4 py-3 text-ink-soft">
                    {account_email ?? account_phone ?? <span className="text-ink-muted">{t("No login")}</span>}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-ink-muted">
                    {formatDate(patient.created_at, lang)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
