import type { ExerciseItem } from "@/lib/api";
import { conditionName, equipmentName, injuryName, localName, needsEquipment } from "@/lib/clinical-terms";
import type { Lang } from "@/lib/use-lang";
import { IconYoutube } from "@/components/icons";
import { buttonSecondary } from "@/components/ui";

const LABELS = {
  en: {
    needs: (e: string) => `Needs: ${e}`,
    easierFirst: "Start with the easier version:",
    withInjury: (regions: string) =>
      `With your injury (${regions}): keep to a range that does not hurt, and stop if it hurts.`,
    howTo: "How to do it",
    easier: "Easier version:",
    takeCare: "Take care:",
    video: "Watch on YouTube",
    similarVideo: "Watch a similar exercise on YouTube",
    newTab: "(opens in a new tab)",
    source: "Source",
  },
  bn: {
    needs: (e: string) => `লাগবে: ${e}`,
    easierFirst: "সহজ রূপটি দিয়ে শুরু করুন:",
    withInjury: (regions: string) =>
      `আপনার আঘাত থাকায় (${regions}): যতটুকু করলে ব্যথা হয় না ততটুকুই করুন, ব্যথা হলে থামুন।`,
    howTo: "কীভাবে করবেন",
    easier: "সহজ রূপ:",
    takeCare: "সাবধান:",
    video: "ইউটিউবে দেখুন",
    similarVideo: "একই ধরনের ব্যায়াম ইউটিউবে দেখুন",
    newTab: "(নতুন ট্যাবে খুলবে)",
    source: "উৎস",
  },
} as const;

/**
 * One exercise of the prescription: its name and dose, what this patient
 * should do differently (the easier version at 65 and over or with an injury
 * it is rated "modify" for, a line to stay pain-free with that injury, the
 * dataset's note for each of their conditions it is allowed with care for), a button to
 * its demonstration video on YouTube (labelled as a similar exercise when the
 * dataset found no exact match), and, on request, how to do it. `compact`
 * keeps the name, dose and cautions only (the printed report). The dataset's
 * text is English; from engine 0.17.0 the plan also carries the project's
 * Bangla, shown in Bangla where there is one. A plan made before engine
 * 0.12.0 has only a name.
 */
export function ExerciseItemView({
  ex,
  lang,
  compact = false,
  staff = false,
}: {
  ex: ExerciseItem;
  lang: Lang;
  compact?: boolean;
  staff?: boolean;
}) {
  const t = LABELS[lang];
  // the plan's Bangla where it has one (engine 0.17.0), else the dataset's English
  const say = (en?: string, bn?: string) => (lang === "bn" && bn) || en || "";
  const howTo = say(ex.how_to, ex.how_to_bn);
  const easier = say(ex.easier_version, ex.easier_version_bn);
  const safety = say(ex.safety_notes, ex.safety_notes_bn);
  const cautions = (ex.condition_notes ?? []).filter((n) => n.modify);
  const showEasierFirst = Boolean(ex.use_easier_version && easier);
  const hasDetails = Boolean(howTo || safety || (easier && !showEasierFirst) || (staff && ex.source?.name));
  // staff read the source's own dose; patients the engine's plain version
  const dose = staff ? ex.dose_source || ex.dose : say(ex.dose, ex.dose_bn);

  return (
    <div>
      <p className="font-medium text-ink">{localName(ex, lang)}</p>
      {dose && <p className="text-sm text-ink-soft">{dose}</p>}
      {!compact && needsEquipment(ex.equipment) && (
        <p className="text-sm text-ink-muted">{t.needs(equipmentName(ex.equipment, lang))}</p>
      )}
      {showEasierFirst && (
        <p className="mt-1.5 text-sm text-ink-strong">
          <span className="font-semibold">{t.easierFirst}</span> {easier}
        </p>
      )}
      {(ex.injury_modify ?? []).length > 0 && (
        <p className="mt-1.5 border-l-2 border-watch-mark pl-2 text-sm text-ink-strong">
          {t.withInjury((ex.injury_modify ?? []).map((r) => injuryName(r, lang)).join(", "))}
        </p>
      )}
      {cautions.map((n) => (
        <p key={n.condition} className="mt-1.5 border-l-2 border-watch-mark pl-2 text-sm text-ink-strong">
          <span className="font-semibold">{conditionName(n.condition, lang)}:</span> {say(n.note, n.note_bn)}
        </p>
      ))}
      {!compact && ex.video && (
        <div className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1">
          <a href={ex.video.url} target="_blank" rel="noopener noreferrer" className={buttonSecondary}>
            <IconYoutube className="h-5 w-5 shrink-0" />
            {ex.video.match === "exact" ? t.video : t.similarVideo}
            <span className="sr-only"> {t.newTab}</span>
          </a>
          {ex.video.channel && <span className="text-sm text-ink-muted">{ex.video.channel}</span>}
        </div>
      )}
      {!compact && hasDetails && (
        <details className="mt-2">
          <summary className="cursor-pointer text-sm font-semibold text-clinical hover:underline">
            {t.howTo}
          </summary>
          <div className="mt-1.5 space-y-1.5 text-sm leading-6 text-ink-soft">
            {howTo && <p>{howTo}</p>}
            {easier && !showEasierFirst && (
              <p>
                <span className="font-semibold text-ink-strong">{t.easier}</span> {easier}
              </p>
            )}
            {safety && (
              <p>
                <span className="font-semibold text-ink-strong">{t.takeCare}</span> {safety}
              </p>
            )}
            {staff && ex.source?.name && (
              <p className="text-ink-muted">
                {t.source}:{" "}
                {ex.source.url ? (
                  <a href={ex.source.url} target="_blank" rel="noopener noreferrer" className="hover:underline">
                    {ex.source.name}
                  </a>
                ) : (
                  ex.source.name
                )}
              </p>
            )}
          </div>
        </details>
      )}
    </div>
  );
}
