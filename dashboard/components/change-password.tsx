"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useT } from "@/lib/use-t";
import { ErrorNote, Field, buttonPrimary, buttonSecondary, inputClass } from "@/components/ui";

/** Choose a new password. `forced` is the screen an account signed in with
 * a temporary password sees instead of the app (the API refuses everything
 * else until it is done); otherwise it is the form behind "Change password". */
export function ChangePasswordForm({
  forced = false,
  onDone,
  onCancel,
}: {
  forced?: boolean;
  onDone?: () => void;
  onCancel?: () => void;
}) {
  const { t } = useT();
  const { signIn } = useAuth();
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [again, setAgain] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (next !== again) {
      setError("The two new passwords are not the same.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      // the answer is a fresh session: every other one was signed out
      signIn(await api.changePassword({ current_password: current, new_password: next }));
      onDone?.();
    } catch (err) {
      setError((err as Error).message);
      setBusy(false);
    }
  };

  return (
    <form onSubmit={submit} className="space-y-4">
      {error && <ErrorNote message={error} />}
      <Field label={forced ? t("Temporary password") : t("Current password")}>
        <input
          className={inputClass}
          type="password"
          required
          autoComplete="current-password"
          value={current}
          onChange={(e) => setCurrent(e.target.value)}
        />
      </Field>
      <Field label={t("New password")} hint={t("At least 8 characters.")}>
        <input
          className={inputClass}
          type="password"
          required
          minLength={8}
          autoComplete="new-password"
          value={next}
          onChange={(e) => setNext(e.target.value)}
        />
      </Field>
      <Field label={t("New password again")}>
        <input
          className={inputClass}
          type="password"
          required
          minLength={8}
          autoComplete="new-password"
          value={again}
          onChange={(e) => setAgain(e.target.value)}
        />
      </Field>
      <div className="flex flex-wrap gap-2">
        <button type="submit" disabled={busy} className={buttonPrimary}>
          {busy ? t("Saving…") : t("Save new password")}
        </button>
        {onCancel && (
          <button type="button" className={buttonSecondary} onClick={onCancel}>
            {t("Cancel")}
          </button>
        )}
      </div>
    </form>
  );
}

/** What an account with a temporary password sees in place of the app. */
export function ChooseNewPassword() {
  const { t } = useT();
  return (
    <div className="mx-auto max-w-md space-y-4 rounded-xl border border-line bg-surface p-6">
      <div>
        <h1 className="font-display text-xl font-bold text-ink">{t("Choose a new password")}</h1>
        <p className="mt-1 text-sm text-ink-soft">
          {t("You signed in with a temporary password. Choose your own to go on; the temporary one stops working.")}
        </p>
      </div>
      <ChangePasswordForm forced />
    </div>
  );
}
