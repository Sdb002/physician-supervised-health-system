"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { ReactNode, useEffect, useState } from "react";
import { Role, User, api, signInName } from "@/lib/api";
import { TASKS_CHANGED, TasksChanged, markReportSeen, newestReady, openedReport, seenReport } from "@/lib/patient-notices";
import { QUESTIONS_CHANGED, REPLIES_SEEN, unreadReplies } from "@/lib/chat";
import { useAuth } from "@/lib/auth";
import { Lang, useLang } from "@/lib/use-lang";
import { bnDigits } from "@/lib/ui-text";
import {
  IconActivity,
  IconClipboard,
  IconCookingPot,
  IconDashboard,
  IconFileText,
  IconHeartPulse,
  IconHome,
  IconListChecks,
  IconLock,
  IconLogout,
  IconMessage,
  IconStethoscope,
  IconUsers,
  IconUtensils,
} from "@/components/icons";
import { Avatar, Skeleton, focusRing } from "@/components/ui";
import { ThemeToggle } from "@/components/theme-toggle";
import { LangSwitch } from "@/components/lang-switch";
import { Brand, BrandMark } from "@/components/brand";
import { ChangePasswordForm, ChooseNewPassword } from "@/components/change-password";
import { Modal } from "@/components/modal";

interface NavItem {
  href: string;
  label: string | Record<Lang, string>;
  icon: (cls: string) => ReactNode;
  /** false: in the side menu only; a phone reaches it another way */
  inTabBar?: false;
}

/** The plan assistant's name in the menu and on its button. */
const ASK: Record<Lang, string> = { en: "Ask about your plan", bn: "পরিকল্পনা নিয়ে জিজ্ঞাসা" };

const ROLE_CONFIG: Record<Role, { portal: string | Record<Lang, string>; nav: NavItem[] }> = {
  admin: {
    portal: { en: "Administration", bn: "প্রশাসন" },
    nav: [
      { href: "/admin", label: { en: "Overview", bn: "সারসংক্ষেপ" }, icon: (c) => <IconDashboard className={c} /> },
      { href: "/admin/doctors", label: { en: "Doctors", bn: "চিকিৎসক" }, icon: (c) => <IconStethoscope className={c} /> },
      { href: "/admin/patients", label: { en: "Patients", bn: "রোগী" }, icon: (c) => <IconHeartPulse className={c} /> },
      { href: "/admin/users", label: { en: "Users", bn: "ব্যবহারকারী" }, icon: (c) => <IconUsers className={c} /> },
    ],
  },
  doctor: {
    portal: { en: "Physician", bn: "চিকিৎসক" },
    nav: [
      { href: "/doctor", label: { en: "Today", bn: "আজ" }, icon: (c) => <IconHome className={c} /> },
      { href: "/doctor/review", label: { en: "Review queue", bn: "পর্যালোচনার তালিকা" }, icon: (c) => <IconClipboard className={c} /> },
      { href: "/doctor/patients", label: { en: "Patients", bn: "রোগী" }, icon: (c) => <IconUsers className={c} /> },
      { href: "/doctor/questions", label: { en: "Questions", bn: "প্রশ্ন" }, icon: (c) => <IconMessage className={c} /> },
    ],
  },
  patient: {
    portal: { en: "Patient", bn: "রোগী" },
    nav: [
      { href: "/patient", label: { en: "Home", bn: "হোম" }, icon: (c) => <IconHome className={c} /> },
      { href: "/patient/today", label: { en: "Today", bn: "আজ" }, icon: (c) => <IconListChecks className={c} /> },
      { href: "/patient/reports", label: { en: "Reports", bn: "রিপোর্ট" }, icon: (c) => <IconFileText className={c} /> },
      { href: "/patient/foods", label: { en: "Meals", bn: "খাবার" }, icon: (c) => <IconUtensils className={c} /> },
      { href: "/patient/recipes", label: { en: "Recipes", bn: "রান্না" }, icon: (c) => <IconCookingPot className={c} /> },
      { href: "/patient/exercise", label: { en: "Exercise", bn: "ব্যায়াম" }, icon: (c) => <IconActivity className={c} /> },
      // six tabs fill a phone's bar: there the assistant is the round button above it
      {
        href: "/patient/chat",
        label: ASK,
        icon: (c) => <IconMessage className={c} />,
        inTabBar: false,
      },
    ],
  },
};

const NEW_REPLIES: Record<Lang, (n: number) => string> = {
  en: (n) => `${n} new ${n === 1 ? "reply" : "replies"} from your doctor`,
  bn: (n) => `চিকিৎসকের ${bnDigits(String(n))}টি নতুন উত্তর`,
};
const WAITING_QUESTIONS: Record<Lang, (n: number) => string> = {
  en: (n) => `${n} ${n === 1 ? "question" : "questions"} waiting for a reply`,
  bn: (n) => `${bnDigits(String(n))}টি প্রশ্ন উত্তরের অপেক্ষায়`,
};

const SIGN_OUT: Record<Lang, string> = { en: "Sign out", bn: "সাইন আউট" };
const CHANGE_PASSWORD: Record<Lang, string> = { en: "Change password", bn: "পাসওয়ার্ড বদলান" };
const NEW_PLAN: Record<Lang, string> = { en: "New", bn: "নতুন" };
const NEW_PLAN_LONG: Record<Lang, string> = {
  en: "a new plan from your doctor",
  bn: "ডাক্তারের দেওয়া নতুন পরিকল্পনা",
};
const TASKS_LEFT: Record<Lang, (n: number) => string> = {
  en: (n) => `${n} ${n === 1 ? "task" : "tasks"} left today`,
  bn: (n) => `আজ আরও ${bnDigits(String(n))}টি কাজ বাকি`,
};

/** What the patient's menu marks: today's tasks still to do, and a plan the
 * doctor approved that has not been opened on this device
 * (lib/patient-notices.ts). Read again on every page change. */
function usePatientNotices(user: User | null, pathname: string) {
  const [left, setLeft] = useState(0);
  const [newReport, setNewReport] = useState(false);
  const [replies, setReplies] = useState(0);
  const patient = user?.role === "patient" && !user.must_change_password ? user : null;

  useEffect(() => {
    if (patient === null) return;
    const opened = openedReport(pathname);
    if (opened !== null) markReportSeen(patient.id, opened);
    let live = true;
    api.myTasks().then((view) => live && setLeft(view.plan ? view.total - view.done : 0)).catch(() => {});
    api
      .myDashboard()
      .then((dash) => live && setNewReport(newestReady(dash.items) > seenReport(patient.id)))
      .catch(() => {});
    // the assistant page marks them read itself
    if (pathname !== "/patient/chat") {
      api.myQuestions().then((list) => live && setReplies(unreadReplies(list))).catch(() => {});
    }
    return () => {
      live = false;
    };
  }, [patient, pathname]);

  useEffect(() => {
    if (patient === null) return;
    const follow = (e: Event) => {
      const { done, total } = (e as CustomEvent<TasksChanged>).detail;
      setLeft(total - done);
    };
    const read = () => setReplies(0);
    window.addEventListener(TASKS_CHANGED, follow);
    window.addEventListener(REPLIES_SEEN, read);
    return () => {
      window.removeEventListener(TASKS_CHANGED, follow);
      window.removeEventListener(REPLIES_SEEN, read);
    };
  }, [patient]);

  return { left, newReport, replies };
}

/** How many of a doctor's patients' questions wait for a reply, read again
 * on every page change and after a reply is sent. */
function useWaitingQuestions(user: User | null, pathname: string) {
  const [waiting, setWaiting] = useState(0);
  const staff = user?.role === "doctor" && !user.must_change_password ? user : null;

  useEffect(() => {
    if (staff === null) return;
    let live = true;
    const read = () =>
      api
        .questionCount()
        .then((c) => live && setWaiting(c.open))
        .catch(() => {});
    read();
    window.addEventListener(QUESTIONS_CHANGED, read);
    return () => {
      live = false;
      window.removeEventListener(QUESTIONS_CHANGED, read);
    };
  }, [staff, pathname]);

  return waiting;
}
const SKIP: Record<Lang, string> = { en: "Skip to main content", bn: "মূল অংশে যান" };
const NAV: Record<Lang, string> = { en: "Main", bn: "প্রধান মেনু" };

const text = (value: string | Record<Lang, string>, lang: Lang) =>
  typeof value === "string" ? value : value[lang];

function isActive(pathname: string, href: string, home: string) {
  if (href === home) return pathname === home;
  return pathname === href || pathname.startsWith(href + "/");
}

export function Shell({ role, children }: { role: Role; children: ReactNode }) {
  const { session, ready, signOut } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const [lang] = useLang();
  const config = ROLE_CONFIG[role];
  const home = config.nav[0].href;
  const [changingPassword, setChangingPassword] = useState(false);
  const notices = usePatientNotices(session?.user ?? null, pathname);
  const waiting = useWaitingQuestions(session?.user ?? null, pathname);

  const countBadge = (n: number, said: string, compact: boolean, tone = "bg-clinical") => (
    <span
      className={`rounded-full ${tone} font-bold text-white ${compact ? "absolute -right-1 -top-1 min-w-4.5 px-1 text-[10px] leading-4.5" : "ml-auto min-w-5.5 px-1.5 text-xs leading-5.5"} text-center`}
    >
      {lang === "bn" ? bnDigits(String(n)) : n}
      <span className="sr-only"> {said}</span>
    </span>
  );

  /** a count or a "new" mark beside a menu item */
  const badge = (href: string, compact: boolean): ReactNode => {
    if (role === "doctor") {
      return href === "/doctor/questions" && waiting > 0
        ? countBadge(waiting, WAITING_QUESTIONS[lang](waiting), compact)
        : null;
    }
    if (role !== "patient") return null;
    if (href === "/patient/today" && notices.left > 0) {
      return countBadge(notices.left, TASKS_LEFT[lang](notices.left), compact);
    }
    if (href === "/patient/chat" && notices.replies > 0) {
      return countBadge(notices.replies, NEW_REPLIES[lang](notices.replies), compact, "bg-crit-ink");
    }
    if (href === "/patient/reports" && notices.newReport) {
      return compact ? (
        <span className="absolute -right-0.5 -top-0.5 h-2.5 w-2.5 rounded-full bg-crit-ink ring-2 ring-surface">
          <span className="sr-only">{NEW_PLAN_LONG[lang]}</span>
        </span>
      ) : (
        <span className="ml-auto rounded-full bg-crit-tint px-2 text-xs font-bold leading-5.5 text-crit-ink">
          {NEW_PLAN[lang]}
          <span className="sr-only">: {NEW_PLAN_LONG[lang]}</span>
        </span>
      );
    }
    return null;
  };

  useEffect(() => {
    if (ready && (session === null || session.user.role !== role)) {
      router.replace(`/login/${role}`);
    }
  }, [ready, session, role, router]);

  if (!ready || session === null || session.user.role !== role) {
    return (
      <div className="mx-auto max-w-5xl space-y-4 p-6">
        <Skeleton className="h-8 w-56" />
        <Skeleton className="h-24" />
        <Skeleton className="h-64" />
      </div>
    );
  }

  const user = session.user;

  // a temporary password: nothing else works until the account chooses its own
  if (user.must_change_password) {
    return (
      <div className="min-h-screen bg-canvas px-4 py-8">
        <div className="mx-auto mb-6 flex max-w-md items-center justify-between gap-3">
          <Brand caption={text(config.portal, lang)} lang={lang} />
          <div className="flex items-center gap-1.5">
            <LangSwitch />
            <button
              onClick={signOut}
              aria-label={SIGN_OUT[lang]}
              title={SIGN_OUT[lang]}
              className={`cursor-pointer rounded-lg p-2 text-ink-muted hover:bg-surface-soft ${focusRing}`}
            >
              <IconLogout className="h-5 w-5" />
            </button>
          </div>
        </div>
        <ChooseNewPassword />
      </div>
    );
  }

  const passwordButton = (cls: string) => (
    <button
      onClick={() => setChangingPassword(true)}
      aria-label={CHANGE_PASSWORD[lang]}
      title={CHANGE_PASSWORD[lang]}
      className={`shrink-0 cursor-pointer rounded-lg p-2 text-ink-muted transition-colors duration-150 hover:bg-surface hover:text-ink ${focusRing}`}
    >
      <IconLock className={cls} />
    </button>
  );

  return (
    <div className="flex min-h-screen">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-surface focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-ink focus:shadow-lg focus:outline-2 focus:outline-offset-2 focus:outline-clinical"
      >
        {SKIP[lang]}
      </a>

      {/* desktop rail */}
      <aside className="sticky top-0 hidden h-screen w-64 shrink-0 flex-col border-r border-line bg-surface md:flex print:hidden!">
        <Link href={home} className={`mx-3 mt-4 rounded-lg px-2 py-1.5 ${focusRing}`}>
          <Brand caption={text(config.portal, lang)} lang={lang} />
        </Link>

        <nav aria-label={NAV[lang]} className="mt-6 flex-1 space-y-1 overflow-y-auto px-3">
          {config.nav.map((item) => {
            const active = isActive(pathname, item.href, home);
            return (
              <Link
                key={item.href}
                href={item.href}
                lang={lang}
                aria-current={active ? "page" : undefined}
                className={`relative flex items-center gap-3 rounded-lg px-3 py-2.5 text-[15px] transition-colors duration-150 ${focusRing} ${
                  active
                    ? "bg-clinical-tint font-semibold text-clinical before:absolute before:-left-3 before:top-2 before:bottom-2 before:w-1 before:rounded-r-full before:bg-clinical"
                    : "font-medium text-ink-soft hover:bg-surface-soft hover:text-ink"
                }`}
              >
                {item.icon("h-5 w-5 shrink-0")}
                {text(item.label, lang)}
                {badge(item.href, false)}
              </Link>
            );
          })}
        </nav>

        <div className="space-y-2 border-t border-line p-3">
          <LangSwitch className="flex w-full" />
          <ThemeToggle />
          <div className="flex items-center gap-3 rounded-xl bg-surface-soft p-2.5">
            <Avatar name={user.name} />
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-semibold text-ink">{user.name}</p>
              <p className="truncate text-xs text-ink-muted">{signInName(user)}</p>
            </div>
            {passwordButton("h-4.5 w-4.5")}
            <button
              onClick={signOut}
              aria-label={SIGN_OUT[lang]}
              title={SIGN_OUT[lang]}
              className={`shrink-0 cursor-pointer rounded-lg p-2 text-ink-muted transition-colors duration-150 hover:bg-surface hover:text-ink ${focusRing}`}
            >
              <IconLogout className="h-4.5 w-4.5" />
            </button>
          </div>
        </div>
      </aside>

      <div className="min-w-0 flex-1">
        {/* compact top bar */}
        <header className="sticky top-0 z-20 flex items-center justify-between gap-3 border-b border-line bg-surface/95 px-4 py-2.5 backdrop-blur md:hidden print:hidden!">
          <Link href={home} className={`flex min-w-0 items-center gap-2.5 rounded-md ${focusRing}`}>
            <BrandMark className="h-9 w-9" />
            <span lang="bn" className="font-display truncate text-[17px] font-bold text-ink">
              স্বাস্থ্য পরিকল্পনা
            </span>
          </Link>
          <div className="flex shrink-0 items-center gap-1.5">
            <LangSwitch />
            {passwordButton("h-5 w-5")}
            <button
              onClick={signOut}
              aria-label={SIGN_OUT[lang]}
              className={`cursor-pointer rounded-lg p-2 text-ink-muted hover:bg-surface-soft ${focusRing}`}
            >
              <IconLogout className="h-5 w-5" />
            </button>
          </div>
        </header>

        <main
          id="main-content"
          className={`mx-auto max-w-6xl px-4 pt-5 sm:px-6 md:px-8 md:pb-14 md:pt-9 print:max-w-none print:p-0 ${
            role === "patient" ? "pb-40" : "pb-28"
          }`}
        >
          {children}
        </main>

        {/* the plan assistant on a phone, above the tab bar (beside the
            side menu's item on a computer) */}
        {role === "patient" && pathname !== "/patient/chat" && (
          <Link
            href="/patient/chat"
            lang={lang}
            aria-label={
              notices.replies > 0
                ? `${ASK[lang]}: ${NEW_REPLIES[lang](notices.replies)}`
                : ASK[lang]
            }
            className="fixed bottom-[calc(5rem+env(safe-area-inset-bottom))] right-4 z-30 flex h-14 w-14 items-center justify-center rounded-full bg-clinical text-on-clinical shadow-lg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-clinical md:hidden print:hidden!"
          >
            <IconMessage className="h-6 w-6" />
            {notices.replies > 0 && (
              <span
                aria-hidden="true"
                className="absolute -right-0.5 -top-0.5 min-w-5 rounded-full bg-crit-ink px-1 text-center text-[11px] font-bold leading-5 text-white ring-2 ring-surface"
              >
                {lang === "bn" ? bnDigits(String(notices.replies)) : notices.replies}
              </span>
            )}
          </Link>
        )}

        {/* bottom tab bar: thumb-reachable, labels always visible */}
        <nav
          aria-label={NAV[lang]}
          className="fixed inset-x-0 bottom-0 z-20 border-t border-line bg-surface/95 pb-[env(safe-area-inset-bottom)] backdrop-blur md:hidden print:hidden!"
        >
          <ul className="mx-auto flex max-w-lg">
            {config.nav.filter((item) => item.inTabBar !== false).map((item) => {
              const active = isActive(pathname, item.href, home);
              return (
                <li key={item.href} className="flex-1">
                  <Link
                    href={item.href}
                    lang={lang}
                    aria-current={active ? "page" : undefined}
                    className={`flex flex-col items-center gap-0.5 px-1 pb-2 pt-2.5 text-[11px] leading-tight ${focusRing} ${
                      active ? "font-bold text-clinical" : "font-medium text-ink-muted"
                    }`}
                  >
                    <span
                      className={`relative flex h-7 w-12 items-center justify-center rounded-full ${
                        active ? "bg-clinical-tint" : ""
                      }`}
                    >
                      {item.icon("h-5 w-5")}
                      {badge(item.href, true)}
                    </span>
                    {text(item.label, lang)}
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>
      </div>

      {changingPassword && (
        <Modal title={CHANGE_PASSWORD[lang]} onClose={() => setChangingPassword(false)}>
          <ChangePasswordForm onDone={() => setChangingPassword(false)} onCancel={() => setChangingPassword(false)} />
        </Modal>
      )}
    </div>
  );
}
