"use client";

import { useEffect, useMemo, useState } from "react";
import { api, signInName, User } from "@/lib/api";
import { formatDate } from "@/lib/clinical-terms";
import { did, pid } from "@/lib/format";
import { useT } from "@/lib/use-t";
import { IconUsers } from "@/components/icons";
import {
  Avatar,
  Badge,
  EmptyState,
  ErrorNote,
  PageHeader,
  SearchInput,
  Skeleton,
  linkButton,
} from "@/components/ui";

/* Roles and account states as the table says them. */
const WORDS: Record<string, string> = {
  admin: "Admin",
  doctor: "Doctor",
  patient: "Patient",
  pending: "Pending",
  active: "Active",
  rejected: "Rejected",
};

function userDisplayId(user: User): string | null {
  if (user.role === "doctor") return did(user.id);
  if (user.role === "patient" && user.patient_id != null) return pid(user.patient_id);
  return null;
}

export default function AdminUsersPage() {
  const [users, setUsers] = useState<User[] | null>(null);
  const [query, setQuery] = useState("");
  const [error, setError] = useState<string | null>(null);
  const { t, lang } = useT();
  // a temporary password just set, shown once beside its account
  const [temporary, setTemporary] = useState<{ userId: number; password: string } | null>(null);
  const [confirming, setConfirming] = useState<number | null>(null);
  const [resetError, setResetError] = useState<string | null>(null);

  const reset = async (user: User) => {
    setResetError(null);
    try {
      const { temporary_password } = await api.adminResetPassword(user.id);
      setTemporary({ userId: user.id, password: temporary_password });
      setConfirming(null);
    } catch (err) {
      setResetError((err as Error).message);
    }
  };

  useEffect(() => {
    api.adminUsers().then(setUsers).catch((e) => setError(e.message));
  }, []);

  const visible = useMemo(() => {
    if (users === null) return null;
    const q = query.trim().toLowerCase();
    if (!q) return users;
    return users.filter((u) =>
      [u.name, u.email ?? "", u.phone ?? "", u.role, u.status, userDisplayId(u) ?? ""]
        .join(" ")
        .toLowerCase()
        .includes(q)
    );
  }, [users, query]);

  if (error) return <ErrorNote message={error} />;

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("Users")}
        subtitle={users ? t("{count} accounts across all roles", { count: users.length }) : undefined}
        action={
          <SearchInput
            value={query}
            onChange={setQuery}
            placeholder={t("Search name, email, PID or DID")}
          />
        }
      />

      {resetError && <ErrorNote message={resetError} />}

      {visible === null ? (
        <Skeleton className="h-48" />
      ) : visible.length === 0 ? (
        <EmptyState
          title={query ? t("No users match your search") : t("No users yet")}
          icon={<IconUsers className="h-5 w-5" />}
        />
      ) : (
        <div className="overflow-x-auto rounded-xl border border-line bg-surface">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-line bg-surface-soft text-ink-muted">
              <tr>
                <th scope="col" className="px-5 py-3 font-semibold">{t("User")}</th>
                <th scope="col" className="px-4 py-3 font-semibold">{t("Role")}</th>
                <th scope="col" className="px-4 py-3 font-semibold">{t("Status")}</th>
                <th scope="col" className="px-4 py-3 font-semibold">{t("Joined")}</th>
                <th scope="col" className="px-4 py-3 font-semibold">{t("Password")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {visible.map((user) => (
                <tr key={user.id} className="hover:bg-surface-soft">
                  <td className="px-5 py-3">
                    <div className="flex items-center gap-3">
                      <Avatar name={user.name} />
                      <div className="min-w-0">
                        <p className="font-semibold text-ink">{user.name}</p>
                        <p className="text-ink-muted">
                          {userDisplayId(user) && <span>{userDisplayId(user)}, </span>}
                          {[user.email, user.phone].filter(Boolean).join(", ") || signInName(user)}
                        </p>
                      </div>
                    </div>
                  </td>
                  <td className="px-4 py-3">
                    <Badge kind={user.role}>{t(WORDS[user.role] ?? user.role)}</Badge>
                  </td>
                  <td className="px-4 py-3">
                    <Badge kind={user.status}>{t(WORDS[user.status] ?? user.status)}</Badge>
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-ink-muted">
                    {formatDate(user.created_at, lang)}
                  </td>
                  <td className="px-4 py-3">
                    {/* an admin's own password is set in the server's configuration */}
                    {user.role === "admin" ? null : temporary?.userId === user.id ? (
                      <span className="block">
                        <span className="select-all font-mono font-bold text-ink">{temporary.password}</span>
                        <span className="block text-xs text-ink-muted">{t("Shown once. They choose their own at sign-in.")}</span>
                      </span>
                    ) : confirming === user.id ? (
                      <span className="flex flex-wrap gap-x-3">
                        <button className={linkButton} onClick={() => reset(user)}>
                          {t("Reset password")}
                        </button>
                        <button className={linkButton} onClick={() => setConfirming(null)}>
                          {t("Cancel")}
                        </button>
                      </span>
                    ) : (
                      <button className={linkButton} onClick={() => setConfirming(user.id)}>
                        {t("Reset…")}
                      </button>
                    )}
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
