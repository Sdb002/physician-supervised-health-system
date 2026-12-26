/** A plan's average day against the patient's daily nutrient targets, for the
 * reviewing physician.
 *
 * The engine works out every percentage (src/diet/meal_plan.py `coverage`) and
 * says which nutrients are no goal for the patient (`ruled_out`: potassium
 * with kidney disease). This only puts them in reading order and names the
 * ones that fall short. A nutrient is short when the whole percentage shown
 * is under 100, so no row reads 100% and is called short. */

export type CoverageStatus = "met" | "short" | "no_target";

export interface CoverageRow {
  nutrient: string;
  /** the plan's average day, in the nutrient's unit */
  amount: number;
  target: number;
  percent: number;
  status: CoverageStatus;
}

/** Protein and fibre, the minerals, then the vitamins, for every patient alike. */
const ORDER = [
  "protein_g", "fiber_g", "iron_mg", "calcium_mg", "zinc_mg", "potassium_mg", "folate_ug", "vit_a_ug", "vit_c_mg",
];

/** Where a nutrient the list above does not know yet goes: last. */
const place = (nutrient: string) => (ORDER.includes(nutrient) ? ORDER.indexOf(nutrient) : ORDER.length);

export function coverageRows(
  plan: { totals?: Record<string, number>; coverage?: Record<string, number> },
  targets: Record<string, number>,
  ruledOut: readonly string[]
): CoverageRow[] {
  return Object.entries(plan.coverage ?? {})
    .filter(([nutrient]) => targets[nutrient] > 0)
    .map(([nutrient, percent]) => ({
      nutrient,
      amount: plan.totals?.[nutrient] ?? 0,
      target: targets[nutrient],
      percent,
      status: ruledOut.includes(nutrient) ? ("no_target" as const) : percent < 100 ? ("short" as const) : ("met" as const),
    }))
    .sort((a, b) => place(a.nutrient) - place(b.nutrient));
}

/** The short ones, furthest from the target first. */
export const shortfalls = (rows: readonly CoverageRow[]) =>
  rows.filter((row) => row.status === "short").sort((a, b) => a.percent - b.percent);

/** The unit a nutrient's column is in, from its name: iron_mg, folate_ug. */
export const nutrientUnit = (nutrient: string) => nutrient.slice(nutrient.lastIndexOf("_") + 1);
