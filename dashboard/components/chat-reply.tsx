/* One answer of the plan assistant, in the patient's language.
 *
 * The server says what the answer is (src/chat/answer.py): which dishes,
 * foods and exercises of the approved plan, and why. This file only words it,
 * with the same helpers and components as the plan pages, so the assistant
 * says a thing the way the rest of the app does. Every sentence is fixed
 * here, in English and Bangla; no part of an answer is written by an AI. */

import Link from "next/link";
import type { ChatCheck, ChatPlannedExercise, ChatRecipe, ChatReply, MealItem } from "@/lib/api";
import {
  MEAL_ORDER,
  conditionName,
  formatDate,
  localName,
  mealName,
  portionText,
  saltCutPercent,
  weekdayName,
} from "@/lib/clinical-terms";
import { STARTERS, joinList, leftOutReason, whenText } from "@/lib/chat";
import { dietaryRestrictionLabel } from "@/lib/patient-options";
import { TEASPOON_HOW, saltTeaspoons } from "@/lib/salt-spoons";
import { translate } from "@/lib/ui-text";
import type { Lang } from "@/lib/use-lang";
import { ExerciseItemView } from "@/components/exercise-item";
import { IconAlert, IconChevronRight, IconClock } from "@/components/icons";
import { focusRing } from "@/components/ui";

type Relative = "today" | "tomorrow" | null | undefined;

const L = {
  en: {
    mealsOn: (on: string) => `Your meals ${on}`,
    mealOn: (meal: string, on: string) => `Your ${meal} ${on}`,
    noMeal: (meal: string, on: string) => `No ${meal} is planned ${on}.`,
    noMealPlan: "Your plan has no meal plan to show here. Your report has the details.",
    dayKcal: (kcal: string) => `About ${kcal} kcal is planned for the day.`,
    target: (kcal: string) => `Your daily target is ${kcal} kcal.`,
    daySalt: (spoons: string) => `Cooking salt: ${spoons} per person for all the day's dishes together.`,
    dayNoSalt: "Cook the day's dishes without salt.",
    seeWeek: "See the week's meals",
    exerciseOn: (on: string) => `Your exercise ${on}`,
    restDay: "No exercise is planned: it is a rest day.",
    noExercisePlan: "Your plan has no exercise prescription to show here. Your report has the details.",
    groups: {
      aerobic: "Brisk activity",
      strength: "Strength exercises",
      flexibility: "Stretching",
      balance: "Balance exercises",
    } as Record<string, string>,
    minutes: (n: string) => `${n} minutes`,
    heartRate: (lo: string, hi: string) => `During brisk activity, aim for a heart rate of ${lo} to ${hi} beats a minute.`,
    seeExercise: "How to do your exercises",
    cookMeal: (meal: string, on: string) => `How to cook your ${meal} ${on}`,
    cookDay: (on: string) => `How to cook your dishes ${on}`,
    noDishes: "That meal has no dish to cook: it is single foods only.",
    serving: (g: string, kcal: string) => `1 serving ≈ ${g} g, ${kcal} kcal`,
    minutesShort: (n: string) => `${n} min`,
    ingredients: "Ingredients",
    method: "Method",
    optional: "optional",
    stepsEnglish: "",
    inPlanOn: (when: string) => `In your plan: ${when}.`,
    onDays: (days: string) => `On ${days}.`,
    planned: (name: string) => `${name} is in your plan.`,
    suitable: (name: string) => `${name} is on your list of foods that suit you.`,
    avoid: (name: string) => `${name} is left out of your plan.`,
    avoidExercise: (name: string) => `${name} is left out of your exercise plan, for your safety.`,
    notEaten: (name: string) => `You told your doctor you do not eat ${name}.`,
    contains: (name: string) => `${name} has a food in it that you told your doctor you do not eat.`,
    notInPlan: (name: string) => `${name} is not in your plan. Ask your doctor before adding it.`,
    notInExercisePlan: (name: string) => `${name} is not in your exercise plan. Ask your doctor before starting it.`,
    unknownNamed: (name: string) => `I could not find "${name}" in your plan or in the food list.`,
    unknownWhat: "I could not tell which food or exercise you mean. Try its name in English or Bangla.",
    inYourPlan: "In your plan",
    leftOut: "Left out",
    suits: "Suits you",
    youDoNotEat: "You do not eat",
    conflict: "Your plan and the food list now disagree about this. Please ask your doctor.",
    avoidFor: (condition: string) => `For your ${condition}, avoid:`,
    yourChoices: (choices: string) => `Your food choices: ${choices}.`,
    ownList: "Foods you told your doctor you do not eat:",
    nothingToAvoid: "Your plan lists no foods to avoid.",
    suitFoods: "Foods that suit your plan:",
    eatFor: (condition: string) => `For your ${condition}:`,
    nothingToEat: "Your plan has no list of foods to show here.",
    whyTopicMissing: "Your plan has no rule about that. This is why your plan is as it is:",
    whyNone: "Your report explains why your plan is as it is.",
    gate: "For your safety, foods and exercises that are not suitable for your condition were removed before this plan was made.",
    saltOn: (on: string, spoons: string) =>
      `Cooking salt ${on}: ${spoons} per person for all the day's dishes together.`,
    noSaltOn: (on: string) => `Cooking salt ${on}: none. Cook the day's dishes without it.`,
    saltLess: (percent: string) => `That is ${percent}% less than the recipes list: use the smaller amount.`,
    saltLimit: (g: string) => `It is ${g} g at most, which keeps the day under your plan's salt limit.`,
    noTable: "Add no salt at the table.",
    noSalt: "Your plan does not set a daily salt amount. Your report has the details.",
    doctorComment: (name: string) => `${name} wrote, with your plan:`,
    noteBy: (name: string, date: string) => `A note from ${name}, ${date}:`,
    noNotes: "Your doctor left no note with this plan.",
    emergency: (n: string) => `If this is an emergency, call ${n} now or go to the nearest hospital.`,
    call: (n: string) => `Call ${n}`,
    emergencyAfter: "When you are safe, tell your doctor.",
    medicine: "I cannot answer questions about medicines. Please ask your doctor.",
    outOfScope:
      "I can only answer questions about your approved plan: your meals, recipes, exercise, salt, and foods to eat or avoid. For this, please ask your doctor.",
    notUnderstood:
      "Sorry, I did not understand that. Try asking about your meals, a recipe, your exercise or a food, or send your question to your doctor.",
    noPlan: "Your doctor has not approved a plan for you yet. Once they do, I can answer questions about it.",
    help: "Ask me about your meals, recipes, exercise, salt, or which foods to eat or avoid. I answer only from the plan your doctor approved.",
    tryThese: "You can ask, for example:",
  },
  bn: {
    mealsOn: (on: string) => `${on} খাবার`,
    mealOn: (meal: string, on: string) => `${on} ${meal}`,
    noMeal: (meal: string, on: string) => `${on} ${meal} পরিকল্পনায় নেই।`,
    noMealPlan: "আপনার পরিকল্পনায় এখানে দেখানোর মতো খাবারের তালিকা নেই। বিস্তারিত আপনার রিপোর্টে আছে।",
    dayKcal: (kcal: string) => `দিনে প্রায় ${kcal} কিলোক্যালরি পরিকল্পিত।`,
    target: (kcal: string) => `আপনার দৈনিক লক্ষ্য ${kcal} কিলোক্যালরি।`,
    daySalt: (spoons: string) => `রান্নার লবণ: একজনের জন্য ওই দিনের সব রান্না মিলিয়ে ${spoons}।`,
    dayNoSalt: "ওই দিনের রান্নায় লবণ দেবেন না।",
    seeWeek: "সপ্তাহের খাবার দেখুন",
    exerciseOn: (on: string) => `${on} ব্যায়াম`,
    restDay: "কোনো ব্যায়াম নেই: সেদিন বিশ্রামের দিন।",
    noExercisePlan: "আপনার পরিকল্পনায় এখানে দেখানোর মতো ব্যায়ামের তালিকা নেই। বিস্তারিত আপনার রিপোর্টে আছে।",
    groups: {
      aerobic: "দ্রুত ব্যায়াম",
      strength: "শক্তির ব্যায়াম",
      flexibility: "স্ট্রেচিং",
      balance: "ভারসাম্যের ব্যায়াম",
    } as Record<string, string>,
    minutes: (n: string) => `${n} মিনিট`,
    heartRate: (lo: string, hi: string) => `দ্রুত ব্যায়ামের সময় হৃদস্পন্দন মিনিটে ${lo} থেকে ${hi} বারের মধ্যে রাখার চেষ্টা করুন।`,
    seeExercise: "ব্যায়ামগুলো কীভাবে করবেন",
    cookMeal: (meal: string, on: string) => `${on} ${meal} কীভাবে রাঁধবেন`,
    cookDay: (on: string) => `${on} রান্না কীভাবে করবেন`,
    noDishes: "ওই বেলায় রান্না করার মতো কোনো পদ নেই।",
    serving: (g: string, kcal: string) => `১ পরিবেশন ≈ ${g} গ্রাম, ${kcal} কিলোক্যালরি`,
    minutesShort: (n: string) => `${n} মিনিট`,
    ingredients: "উপকরণ",
    method: "রান্নার পদ্ধতি",
    optional: "ঐচ্ছিক",
    stepsEnglish: "রান্নার ধাপ ইংরেজিতে দেওয়া আছে।",
    inPlanOn: (when: string) => `আপনার পরিকল্পনায় আছে: ${when}।`,
    onDays: (days: string) => `দিন: ${days}।`,
    planned: (name: string) => `${name} আপনার পরিকল্পনায় আছে।`,
    suitable: (name: string) => `${name} আপনার উপযোগী খাবারের তালিকায় আছে।`,
    avoid: (name: string) => `${name} আপনার পরিকল্পনা থেকে বাদ দেওয়া হয়েছে।`,
    avoidExercise: (name: string) => `আপনার নিরাপত্তার জন্য ${name} আপনার ব্যায়ামের পরিকল্পনা থেকে বাদ দেওয়া হয়েছে।`,
    notEaten: (name: string) => `আপনি চিকিৎসককে জানিয়েছেন যে আপনি ${name} খান না।`,
    contains: (name: string) => `${name}-এ এমন একটি খাবার আছে, যা আপনি খান না বলে চিকিৎসককে জানিয়েছেন।`,
    notInPlan: (name: string) => `${name} আপনার পরিকল্পনায় নেই। যোগ করার আগে আপনার চিকিৎসককে জিজ্ঞেস করুন।`,
    notInExercisePlan: (name: string) => `${name} আপনার ব্যায়ামের পরিকল্পনায় নেই। শুরু করার আগে আপনার চিকিৎসককে জিজ্ঞেস করুন।`,
    unknownNamed: (name: string) => `আপনার পরিকল্পনায় বা খাবারের তালিকায় "${name}" খুঁজে পাইনি।`,
    unknownWhat: "কোন খাবার বা ব্যায়ামের কথা বলছেন, বুঝতে পারিনি। বাংলা বা ইংরেজিতে নামটি লিখে দেখুন।",
    inYourPlan: "আপনার পরিকল্পনায়",
    leftOut: "বাদ দেওয়া",
    suits: "আপনার উপযোগী",
    youDoNotEat: "আপনি খান না",
    conflict: "এ বিষয়ে আপনার পরিকল্পনা আর খাবারের তালিকা এখন মিলছে না। অনুগ্রহ করে আপনার চিকিৎসককে জিজ্ঞেস করুন।",
    avoidFor: (condition: string) => `${condition} থাকায় এগুলো এড়িয়ে চলুন:`,
    yourChoices: (choices: string) => `আপনার খাবারের পছন্দ: ${choices}।`,
    ownList: "যে খাবারগুলো আপনি খান না বলে চিকিৎসককে জানিয়েছেন:",
    nothingToAvoid: "আপনার পরিকল্পনায় এড়িয়ে চলার মতো কোনো খাবারের তালিকা নেই।",
    suitFoods: "আপনার পরিকল্পনার উপযোগী খাবার:",
    eatFor: (condition: string) => `${condition} থাকায়:`,
    nothingToEat: "আপনার পরিকল্পনায় এখানে দেখানোর মতো খাবারের তালিকা নেই।",
    whyTopicMissing: "এ বিষয়ে আপনার পরিকল্পনায় আলাদা কোনো নিয়ম নেই। আপনার পরিকল্পনা কেন এমন, তা এখানে:",
    whyNone: "আপনার পরিকল্পনা কেন এমন, তা আপনার রিপোর্টে লেখা আছে।",
    gate: "আপনার নিরাপত্তার জন্য, আপনার অবস্থার সাথে মানানসই নয় এমন খাবার ও ব্যায়াম এই পরিকল্পনা তৈরির আগেই বাদ দেওয়া হয়েছে।",
    saltOn: (on: string, spoons: string) =>
      `${on} রান্নার লবণ: একজনের জন্য ওই দিনের সব রান্না মিলিয়ে ${spoons}।`,
    noSaltOn: (on: string) => `${on} রান্নায় লবণ দেবেন না।`,
    saltLess: (percent: string) => `এটি রেসিপিতে লেখা পরিমাণের চেয়ে ${percent}% কম: কম পরিমাণটিই ব্যবহার করুন।`,
    saltLimit: (g: string) => `সর্বোচ্চ ${g} গ্রাম, এতে দিনের লবণ আপনার পরিকল্পনার সীমার নিচে থাকে।`,
    noTable: "পাতে আলাদা লবণ নেবেন না।",
    noSalt: "আপনার পরিকল্পনায় দিনের লবণের পরিমাণ ঠিক করা নেই। বিস্তারিত আপনার রিপোর্টে আছে।",
    doctorComment: (name: string) => `${name} পরিকল্পনার সাথে লিখেছেন:`,
    noteBy: (name: string, date: string) => `${name}-এর নোট, ${date}:`,
    noNotes: "আপনার চিকিৎসক এই পরিকল্পনার সাথে কোনো নোট রাখেননি।",
    emergency: (n: string) => `জরুরি অবস্থা হলে এখনই ${n} নম্বরে ফোন করুন বা নিকটস্থ হাসপাতালে যান।`,
    call: (n: string) => `${n}-এ ফোন করুন`,
    emergencyAfter: "নিরাপদ হওয়ার পর আপনার চিকিৎসককে জানান।",
    medicine: "ওষুধ নিয়ে প্রশ্নের উত্তর আমি দিতে পারি না। অনুগ্রহ করে আপনার চিকিৎসককে জিজ্ঞেস করুন।",
    outOfScope:
      "আমি শুধু আপনার অনুমোদিত পরিকল্পনা নিয়ে উত্তর দিতে পারি: খাবার, রান্না, ব্যায়াম, লবণ, আর কী খাবেন বা এড়িয়ে চলবেন। এ বিষয়ে অনুগ্রহ করে আপনার চিকিৎসককে জিজ্ঞেস করুন।",
    notUnderstood:
      "দুঃখিত, বুঝতে পারিনি। খাবার, কোনো রান্না, ব্যায়াম বা কোনো খাবার নিয়ে জিজ্ঞেস করে দেখুন, অথবা প্রশ্নটি আপনার চিকিৎসককে পাঠান।",
    noPlan: "আপনার চিকিৎসক এখনো আপনার পরিকল্পনা অনুমোদন করেননি। অনুমোদন হলে আমি সে বিষয়ে উত্তর দিতে পারব।",
    help: "আপনার খাবার, রান্না, ব্যায়াম, লবণ, বা কী খাবেন আর কী এড়িয়ে চলবেন, তা জিজ্ঞেস করুন। আমি শুধু আপনার চিকিৎসকের অনুমোদিত পরিকল্পনা থেকে উত্তর দিই।",
    tryThese: "যেমন জিজ্ঞেস করতে পারেন:",
  },
} as const;

const num = (n: number, lang: Lang) => n.toLocaleString(lang === "bn" ? "bn-BD" : "en", { maximumFractionDigits: 1 });

/** "today (Saturday)", "on Tuesday"; in Bangla the possessive the headings
 * start with: আজকের, আগামীকালের, মঙ্গলবারের. */
function dayPhrase(day: string, relative: Relative, lang: Lang): string {
  if (lang === "bn") {
    if (relative === "today") return "আজকের";
    if (relative === "tomorrow") return "আগামীকালের";
    return `${weekdayName(day, "bn")}ের`;
  }
  const name = weekdayName(day, "en");
  return relative ? `${relative} (${name})` : `on ${name}`;
}

/** A meal's name inside a sentence: "lunch", দুপুরের খাবার. */
const mealWord = (meal: string, lang: Lang) => (lang === "en" ? mealName(meal, lang).toLowerCase() : mealName(meal, lang));

function Heading({ children }: { children: React.ReactNode }) {
  return <p className="font-semibold text-ink">{children}</p>;
}

function MoreLink({ href, label }: { href: string; label: string }) {
  return (
    <Link href={href} className={`inline-flex items-center gap-0.5 rounded text-sm font-semibold text-clinical hover:underline ${focusRing}`}>
      {label}
      <IconChevronRight className="h-4 w-4" />
    </Link>
  );
}

function MealLines({ lines, lang }: { lines: MealItem[]; lang: Lang }) {
  return (
    <ul className="mt-0.5 space-y-0.5">
      {lines.map((line, i) => (
        <li key={i} className="text-sm leading-snug text-ink-soft">
          {localName(line, lang)}
          <span className="text-ink-muted"> · {portionText(line, lang)}</span>
        </li>
      ))}
    </ul>
  );
}

function Meals({ reply, lang }: { reply: Extract<ChatReply, { kind: "meals" }>; lang: Lang }) {
  const t = L[lang];
  const on = dayPhrase(reply.day, reply.relative, lang);
  if (reply.unplanned) return <p>{t.noMealPlan}</p>;
  const meals = MEAL_ORDER.filter((meal) => (reply.meals[meal] ?? []).length > 0);
  return (
    <div className="space-y-3">
      <Heading>{reply.meal ? t.mealOn(mealWord(reply.meal, lang), on) : t.mealsOn(on)}</Heading>
      {meals.length === 0 ? (
        <p>{t.noMeal(mealWord(reply.meal ?? "", lang), on)}</p>
      ) : (
        meals.map((meal) => (
          <div key={meal}>
            {!reply.meal && <p className="text-sm font-semibold text-ink-strong">{mealName(meal, lang)}</p>}
            <MealLines lines={reply.meals[meal]} lang={lang} />
          </div>
        ))
      )}
      {!reply.meal && meals.length > 0 && (
        <p className="text-sm text-ink-soft">
          {t.dayKcal(num(reply.kcal, lang))}
          {reply.target_kcal ? ` ${t.target(num(reply.target_kcal, lang))}` : ""}
          {reply.salt_g == null
            ? ""
            : ` ${reply.salt_g > 0 ? t.daySalt(saltTeaspoons(reply.salt_g, lang)) : t.dayNoSalt}`}
        </p>
      )}
      <MoreLink href="/patient/foods" label={t.seeWeek} />
    </div>
  );
}

function ExerciseDay({ reply, lang }: { reply: Extract<ChatReply, { kind: "exercise_day" }>; lang: Lang }) {
  const t = L[lang];
  if (reply.unplanned) return <p>{t.noExercisePlan}</p>;
  const hr = reply.target_hr_bpm;
  return (
    <div className="space-y-3">
      <Heading>{t.exerciseOn(dayPhrase(reply.day, reply.relative, lang))}</Heading>
      {reply.groups.length === 0 && <p>{t.restDay}</p>}
      {reply.groups.map((group) => (
        <div key={group.group} className="space-y-2">
          <p className="text-sm font-semibold text-ink-strong">
            {t.groups[group.group] ?? group.group}
            {group.minutes ? ` · ${t.minutes(num(group.minutes, lang))}` : ""}
          </p>
          {group.items.map((ex) => (
            <ExerciseItemView key={ex.exercise_id} ex={ex} lang={lang} />
          ))}
        </div>
      ))}
      {hr && reply.groups.some((g) => g.group === "aerobic") && (
        <p className="text-sm text-ink-soft">{t.heartRate(num(hr[0], lang), num(hr[1], lang))}</p>
      )}
      <MoreLink href="/patient/exercise" label={t.seeExercise} />
    </div>
  );
}

function RecipeCard({ recipe, lang }: { recipe: ChatRecipe; lang: Lang }) {
  const t = L[lang];
  // the method in Bangla when the plan has every step of it (engine 0.17.0)
  const inBangla = lang === "bn" && (recipe.steps_bn?.length ?? 0) > 0;
  const steps = (inBangla ? recipe.steps_bn : recipe.steps) ?? [];
  return (
    <div className="rounded-lg border border-line bg-surface-soft p-3.5">
      <p className="font-semibold text-ink">{localName(recipe, lang)}</p>
      <p className="mt-0.5 flex flex-wrap gap-x-3 text-sm text-ink-muted">
        {recipe.serving_size_g != null && (
          <span>{t.serving(num(Math.round(recipe.serving_size_g), lang), num(Math.round(recipe.per_serving_kcal), lang))}</span>
        )}
        {recipe.total_time_min != null && (
          <span className="inline-flex items-center gap-1">
            <IconClock className="h-4 w-4" />
            {t.minutesShort(num(recipe.total_time_min, lang))}
          </span>
        )}
      </p>
      {recipe.when.length > 0 && <p className="mt-1 text-sm text-ink-soft">{t.inPlanOn(whenText(recipe.when, lang))}</p>}
      {(recipe.ingredients?.length ?? 0) > 0 && (
        <div className="mt-2.5">
          <p className="text-sm font-semibold text-ink-strong">{t.ingredients}</p>
          <ul className="mt-1 list-disc space-y-0.5 pl-5 text-sm text-ink-soft">
            {recipe.ingredients!.map((ing, i) => (
              <li key={i}>
                {ing.household_measure || localName(ing, lang)}
                {ing.optional && <span className="text-ink-muted"> ({t.optional})</span>}
              </li>
            ))}
          </ul>
        </div>
      )}
      {steps.length > 0 && (
        <div className="mt-2.5">
          <p className="text-sm font-semibold text-ink-strong">{t.method}</p>
          <ol className="mt-1 list-decimal space-y-1 pl-5 text-sm leading-6 text-ink-soft marker:font-semibold marker:text-ink-muted">
            {steps.map((step, i) => (
              <li key={i}>{step}</li>
            ))}
          </ol>
          {lang === "bn" && !inBangla && <p className="mt-1 text-xs text-ink-muted">{t.stepsEnglish}</p>}
        </div>
      )}
    </div>
  );
}

function Recipes({ reply, lang }: { reply: Extract<ChatReply, { kind: "recipe" }>; lang: Lang }) {
  const t = L[lang];
  const on = reply.day ? dayPhrase(reply.day, reply.relative, lang) : "";
  return (
    <div className="space-y-3">
      {reply.day && (
        <Heading>{reply.meal ? t.cookMeal(mealWord(reply.meal, lang), on) : t.cookDay(on)}</Heading>
      )}
      {reply.day && reply.recipes.length === 0 && reply.checks.length === 0 && <p>{t.noDishes}</p>}
      {reply.recipes.map((recipe) => (
        <RecipeCard key={recipe.recipe_id} recipe={recipe} lang={lang} />
      ))}
      <Checks checks={reply.checks} lang={lang} />
    </div>
  );
}

function PlannedExercise({ planned, lang }: { planned: ChatPlannedExercise; lang: Lang }) {
  const t = L[lang];
  return (
    <div className="space-y-1">
      <ExerciseItemView ex={planned.item} lang={lang} />
      {planned.days.length > 0 && (
        <p className="text-sm text-ink-soft">
          {t.onDays(joinList(planned.days.map((d) => weekdayName(d, lang)), lang))}
        </p>
      )}
    </div>
  );
}

const isExercisePlan = (entry: object): entry is ChatPlannedExercise => "item" in entry;

const TONE: Record<ChatCheck["status"], string> = {
  planned: "border-ok-mark",
  suitable: "border-ok-mark",
  avoid: "border-crit-mark",
  not_eaten: "border-line-strong",
  not_in_plan: "border-watch-mark",
  unknown: "border-watch-mark",
};

function CheckView({ check, lang }: { check: ChatCheck; lang: Lang }) {
  const t = L[lang];
  const subject = check.subject;
  const name = subject ? localName(subject, lang) : "";
  const exercise = subject?.kind === "exercise" || subject?.kind === "exercise_kind";
  const ownWhole = (check.own ?? []).find((o) => o.contains);
  const headline = !subject
    ? t.unknownWhat
    : {
        planned: t.planned(name),
        suitable: t.suitable(name),
        avoid: exercise ? t.avoidExercise(name) : t.avoid(name),
        not_eaten: ownWhole ? t.contains(name) : t.notEaten(name),
        not_in_plan: exercise ? t.notInExercisePlan(name) : t.notInPlan(name),
        unknown: t.unknownNamed(name),
      }[check.status];
  const planned = check.planned ?? [];
  const foodsPlanned = planned.filter((p) => !isExercisePlan(p)) as { name_en: string; name_bn: string; when?: { day: string; meal: string }[] }[];
  const exercisesPlanned = planned.filter(isExercisePlan);
  const others = (check.own ?? []).filter((o) => !o.contains && localName(o, lang) !== name);
  return (
    <div className={`border-l-4 pl-3 ${TONE[check.status]}`}>
      <p className="font-semibold text-ink">{headline}</p>
      {foodsPlanned.length > 0 && (
        <div className="mt-1">
          <p className="text-sm font-semibold text-ink-strong">{t.inYourPlan}</p>
          <ul className="space-y-0.5 text-sm text-ink-soft">
            {foodsPlanned.map((p, i) => (
              <li key={i}>
                {localName(p, lang)}
                {p.when?.length ? <span className="text-ink-muted"> · {whenText(p.when, lang)}</span> : null}
              </li>
            ))}
          </ul>
        </div>
      )}
      {exercisesPlanned.map((p) => (
        <p key={p.item.exercise_id} className="mt-1 text-sm text-ink-soft">
          {localName(p.item, lang)}
          {p.days.length > 0 && <span className="text-ink-muted"> · {joinList(p.days.map((d) => weekdayName(d, lang)), lang)}</span>}
        </p>
      ))}
      {(check.avoid ?? []).length > 0 && (
        <div className="mt-1">
          <p className="text-sm font-semibold text-ink-strong">{t.leftOut}</p>
          <ul className="space-y-0.5 text-sm text-ink-soft">
            {check.avoid!.map((entry, i) => (
              <li key={i}>
                {localName(entry, lang)}
                {leftOutReason(entry, lang) && <span className="text-ink-muted"> · {leftOutReason(entry, lang)}</span>}
              </li>
            ))}
          </ul>
        </div>
      )}
      {(check.suitable ?? []).length > 0 && (
        <p className="mt-1 text-sm text-ink-soft">
          <span className="font-semibold text-ink-strong">{t.suits}:</span>{" "}
          {joinList(check.suitable!.map((s) => localName(s, lang)), lang)}
        </p>
      )}
      {others.length > 0 && (
        <p className="mt-1 text-sm text-ink-soft">
          <span className="font-semibold text-ink-strong">{t.youDoNotEat}:</span>{" "}
          {joinList(others.map((o) => localName(o, lang)), lang)}
        </p>
      )}
      {check.conflict && <p className="mt-1 text-sm font-semibold text-high-ink">{t.conflict}</p>}
    </div>
  );
}

function Checks({ checks, lang }: { checks: ChatCheck[]; lang: Lang }) {
  if (!checks.length) return null;
  return (
    <div className="space-y-3">
      {checks.map((check, i) => (
        <CheckView key={i} check={check} lang={lang} />
      ))}
    </div>
  );
}

function AvoidList({ reply, lang }: { reply: Extract<ChatReply, { kind: "avoid_list" }>; lang: Lang }) {
  const t = L[lang];
  const empty = !reply.conditions.length && !reply.own.length && !reply.restrictions.length;
  if (empty) return <p>{t.nothingToAvoid}</p>;
  return (
    <div className="space-y-2.5">
      {reply.conditions.map((guide) => {
        const items = [...(guide.avoid_foods ?? []), ...(guide.avoid_dishes ?? [])];
        const condition = lang === "en" ? conditionName(guide.condition, lang).toLowerCase() : conditionName(guide.condition, lang);
        return (
          <div key={guide.condition}>
            <p className="text-sm font-semibold text-ink-strong">{t.avoidFor(condition)}</p>
            {items.length > 0 && <p className="text-sm text-ink-soft">{joinList(items.map((i) => localName(i, lang)), lang)}</p>}
            {guide.avoid_advice && <p className="text-sm text-ink-soft">{guide.avoid_advice[lang] || guide.avoid_advice.en}</p>}
          </div>
        );
      })}
      {reply.restrictions.length > 0 && (
        <p className="text-sm text-ink-soft">
          {t.yourChoices(joinList(reply.restrictions.map((r) => translate(lang, dietaryRestrictionLabel(r))), lang))}
        </p>
      )}
      {reply.own.length > 0 && (
        <div>
          <p className="text-sm font-semibold text-ink-strong">{t.ownList}</p>
          <p className="text-sm text-ink-soft">{joinList(reply.own.map((o) => localName(o, lang)), lang)}</p>
        </div>
      )}
    </div>
  );
}

function EatList({ reply, lang }: { reply: Extract<ChatReply, { kind: "eat_list" }>; lang: Lang }) {
  const t = L[lang];
  if (!reply.foods.length && !reply.conditions.length) return <p>{t.nothingToEat}</p>;
  return (
    <div className="space-y-2.5">
      {reply.foods.length > 0 && (
        <div>
          <p className="text-sm font-semibold text-ink-strong">{t.suitFoods}</p>
          <p className="text-sm text-ink-soft">{joinList(reply.foods.map((f) => localName(f, lang)), lang)}</p>
        </div>
      )}
      {reply.conditions.map((guide) => {
        const condition = lang === "en" ? conditionName(guide.condition, lang).toLowerCase() : conditionName(guide.condition, lang);
        return (
          <div key={guide.condition}>
            <p className="text-sm font-semibold text-ink-strong">{t.eatFor(condition)}</p>
            <p className="text-sm text-ink-soft">{joinList(guide.eat.map((f) => localName(f, lang)), lang)}</p>
          </div>
        );
      })}
    </div>
  );
}

function Why({ reply, lang }: { reply: Extract<ChatReply, { kind: "why" }>; lang: Lang }) {
  const t = L[lang];
  return (
    <div className="space-y-2">
      {reply.topic && !reply.topic_found && reply.reasons.length > 0 && <p>{t.whyTopicMissing}</p>}
      {reply.reasons.length === 0 && <p>{t.whyNone}</p>}
      {reply.reasons.map((reason) => (
        <p key={reason.condition} className="text-sm leading-6 text-ink-soft">
          {reason[lang] || reason.en}
        </p>
      ))}
      {reply.gate_applied && <p className="text-sm text-ink-soft">{t.gate}</p>}
    </div>
  );
}

function Salt({ reply, lang }: { reply: Extract<ChatReply, { kind: "salt" }>; lang: Lang }) {
  const t = L[lang];
  if (reply.salt_g == null) return <p>{t.noSalt}</p>;
  const on = dayPhrase(reply.day, reply.relative, lang);
  if (reply.salt_g <= 0) {
    return (
      <div className="space-y-1">
        <p className="font-semibold text-ink">{t.noSaltOn(on)}</p>
        <p className="text-sm text-ink-soft">{t.noTable}</p>
      </div>
    );
  }
  const cut = saltCutPercent({ salt_g: reply.salt_g, recipe_salt_g: reply.recipe_salt_g ?? undefined });
  return (
    <div className="space-y-1">
      <p className="font-semibold text-ink">{t.saltOn(on, saltTeaspoons(reply.salt_g, lang))}</p>
      {cut > 0 && <p className="text-sm text-ink-soft">{t.saltLess(num(cut, lang))}</p>}
      {reply.sodium_limit_mg != null && <p className="text-sm text-ink-soft">{t.saltLimit(num(reply.salt_g, lang))}</p>}
      <p className="text-sm text-ink-soft">
        {TEASPOON_HOW[lang]} {t.noTable}
      </p>
    </div>
  );
}

function DoctorNotes({ reply, lang }: { reply: Extract<ChatReply, { kind: "doctor_notes" }>; lang: Lang }) {
  const t = L[lang];
  if (!reply.comment.trim() && reply.notes.length === 0) return <p>{t.noNotes}</p>;
  return (
    <div className="space-y-2.5">
      {reply.comment.trim() && (
        <div>
          <p className="text-sm font-semibold text-ink-strong">{t.doctorComment(reply.plan?.approved_by ?? "")}</p>
          <blockquote className="mt-0.5 border-l-2 border-line-strong pl-3 text-sm leading-6 whitespace-pre-line text-ink-soft">
            {reply.comment}
          </blockquote>
        </div>
      )}
      {reply.notes.map((note, i) => (
        <div key={i}>
          <p className="text-sm font-semibold text-ink-strong">
            {t.noteBy(note.physician_name, formatDate(note.updated_at ?? note.created_at, lang))}
          </p>
          <blockquote className="mt-0.5 border-l-2 border-line-strong pl-3 text-sm leading-6 whitespace-pre-line text-ink-soft">
            {note.note}
          </blockquote>
        </div>
      ))}
    </div>
  );
}

function Emergency({ number, lang }: { number: string; lang: Lang }) {
  const t = L[lang];
  return (
    <div role="alert" className="rounded-lg border border-crit-line bg-crit-tint p-3.5 text-crit-ink">
      <p className="flex items-start gap-2 font-semibold">
        <IconAlert className="mt-0.5 h-5 w-5 shrink-0" />
        {t.emergency(number)}
      </p>
      <a
        href={`tel:${number}`}
        className="mt-3 inline-flex min-h-11 items-center justify-center rounded-lg bg-crit-ink px-4 text-sm font-bold text-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-crit-mark"
      >
        {t.call(number)}
      </a>
      <p className="mt-2 text-sm">{t.emergencyAfter}</p>
    </div>
  );
}

/** Questions to tap instead of typing. */
export function Starters({ lang, onAsk, label = true }: { lang: Lang; onAsk: (q: string) => void; label?: boolean }) {
  return (
    <div>
      {label && <p className="text-sm text-ink-muted">{L[lang].tryThese}</p>}
      <ul className="mt-1.5 flex flex-wrap gap-2">
        {STARTERS[lang].map((q) => (
          <li key={q}>
            <button
              type="button"
              onClick={() => onAsk(q)}
              className={`min-h-10 cursor-pointer rounded-full border border-line-strong bg-surface px-3.5 text-sm font-medium text-ink-strong hover:border-clinical hover:text-clinical ${focusRing}`}
            >
              {q}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** What the assistant says when the conversation starts. */
export function Welcome({ lang, onAsk }: { lang: Lang; onAsk: (q: string) => void }) {
  return (
    <div className="space-y-3">
      <p>{L[lang].help}</p>
      <Starters lang={lang} onAsk={onAsk} />
    </div>
  );
}

export function ChatReplyView({ reply, lang, onAsk }: { reply: ChatReply; lang: Lang; onAsk: (q: string) => void }) {
  const t = L[lang];
  switch (reply.kind) {
    case "meals":
      return <Meals reply={reply} lang={lang} />;
    case "exercise_day":
      return <ExerciseDay reply={reply} lang={lang} />;
    case "recipe":
      return <Recipes reply={reply} lang={lang} />;
    case "exercise":
      return (
        <div className="space-y-3">
          {reply.items.map((planned) => (
            <PlannedExercise key={planned.item.exercise_id} planned={planned} lang={lang} />
          ))}
          <Checks checks={reply.checks} lang={lang} />
        </div>
      );
    case "check":
      return <Checks checks={reply.checks} lang={lang} />;
    case "avoid_list":
      return <AvoidList reply={reply} lang={lang} />;
    case "eat_list":
      return <EatList reply={reply} lang={lang} />;
    case "why":
      return <Why reply={reply} lang={lang} />;
    case "salt":
      return <Salt reply={reply} lang={lang} />;
    case "doctor_notes":
      return <DoctorNotes reply={reply} lang={lang} />;
    case "red_flag":
      return <Emergency number={reply.emergency_number} lang={lang} />;
    case "medicine":
      return <p>{t.medicine}</p>;
    case "out_of_scope":
      return <p>{t.outOfScope}</p>;
    case "no_plan":
      return <p>{t.noPlan}</p>;
    case "help":
      return <Welcome lang={lang} onAsk={onAsk} />;
    default:
      return (
        <div className="space-y-3">
          <p>{t.notUnderstood}</p>
          <Starters lang={lang} onAsk={onAsk} />
        </div>
      );
  }
}
