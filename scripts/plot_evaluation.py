"""Figures for the gate ablation and plan audit (scripts/evaluate_plans.py).

Reads the CSV files that script writes to thesis/results and draws:

  thesis/figures/gate_ablation.png  where switching the gate off let an
      excluded item through: per rule and output, the share of patient types
      the rule applies to with at least one such item, under each ranker
  thesis/figures/plan_audit.png     the planned week against fixed targets:
      daily sodium against the limit, daily energy against the target, and
      each nutrient's coverage by the week's average day

Needs matplotlib (pip install -e ".[analysis]"); the app never imports this.
Colours: the validated reference palette's first two categorical slots
(blue for the trained models as shipped, orange for the formula), ink and
hairlines from the same palette. The CSV files are the table view.

    .venv\\Scripts\\python.exe scripts\\plot_evaluation.py
"""

from __future__ import annotations

import csv
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = PROJECT_ROOT / "thesis" / "results"
FIGURES_DIR = PROJECT_ROOT / "thesis" / "figures"

SURFACE = "#ffffff"
INK = "#0b0b0b"
INK_SECONDARY = "#52514e"
INK_MUTED = "#898781"
GRID = "#e1e0d9"
BASELINE = "#c3c2b7"
BAND = "#f0efec"
SERIES = {"ml": "#2a78d6", "formula": "#eb6834"}
SERIES_LABEL = {"ml": "Trained models (as shipped)", "formula": "Deterministic formula (fallback)"}

RULE_LABEL = {
    "hypertension": "High blood pressure", "diabetes": "Diabetes",
    "high_cholesterol": "High cholesterol", "anemia": "Anaemia", "pregnancy": "Pregnancy",
    "knee_osteoarthritis": "Knee osteoarthritis", "older_adult": "Age 65 and over",
    "pregnant_after_first_trimester": "Pregnancy, lying on the back (trimester 2 on)",
    "chronic_kidney_disease": "Kidney disease", "hyperkalemia": "High potassium with kidney disease",
    "male": "Male (female-only items)", "female": "Female (male-only items)",
}
OUTPUT_LABEL = {
    "top_foods": "top foods", "top_recipes": "suggested dishes",
    "condition_eat": "foods to eat per condition", "meal_plan": "week of meals",
    "exercise_beginner": "exercises, beginner", "exercise_intermediate": "exercises, intermediate",
    "exercise_advanced": "exercises, advanced",
}
NUTRIENT_LABEL = {
    "protein_g": "Protein", "fiber_g": "Fibre", "iron_mg": "Iron", "calcium_mg": "Calcium",
    "zinc_mg": "Zinc", "vit_a_ug": "Vitamin A", "vit_c_mg": "Vitamin C",
    "potassium_mg": "Potassium", "folate_ug": "Folate",
}


def _read(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _style(plt) -> None:
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"],
        "font.size": 9, "axes.titlesize": 10, "axes.titleweight": "bold",
        "axes.titlelocation": "left", "axes.labelsize": 9,
        "axes.edgecolor": BASELINE, "axes.linewidth": 0.8, "axes.labelcolor": INK_SECONDARY,
        "xtick.color": INK_SECONDARY, "ytick.color": INK, "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5, "text.color": INK, "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "legend.frameon": False, "legend.fontsize": 8.5,
    })


def _hairline_grid(ax, axis: str) -> None:
    ax.grid(axis=axis, color=GRID, linewidth=0.8, linestyle="-")
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def _quantile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * q
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def _percent(v: float) -> str:
    """A percentage as the paper's tables print it: whole when it is whole,
    otherwise one decimal with halves rounded up (8 of 128 is 6.3%, where
    Python's own rounding gives 6.2%)."""
    if abs(v - round(v)) < 0.05:
        return f"{v:.0f}%"
    return f"{Decimal(repr(v)).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)}%"


def plot_gate_ablation(results_dir: Path, figures_dir: Path, plt) -> Path:
    summary = _read(results_dir / "gate_ablation_summary.csv")
    off = [r for r in summary if r["gate"] == "off" and r["rule"] != "any"]
    on_total = sum(int(r["excluded_items_total"]) for r in summary if r["gate"] == "on")
    patients = max(int(r["patients"]) for r in summary if r["rule"] == "any")
    share = {(r["backend"], r["rule"], r["output"]): float(r["share_with_excluded"]) for r in off}
    pairs = sorted({(rule, output) for _, rule, output in share
                    if any(share.get((b, rule, output), 0) > 0 for b in SERIES)},
                   key=lambda p: (list(RULE_LABEL).index(p[0]), list(OUTPUT_LABEL).index(p[1])))
    # largest effect first within the figure, reading top to bottom
    pairs.sort(key=lambda p: -max(share.get((b, *p), 0) for b in SERIES))

    height = 0.34
    fig_h = 1.1 + 0.42 * len(pairs)
    fig, ax = plt.subplots(figsize=(6.6, fig_h), dpi=200)
    for k, backend in enumerate(SERIES):
        ys = [i + (k - 0.5) * (height + 0.04) for i in range(len(pairs))]
        values = [share.get((backend, *p), 0.0) * 100 for p in pairs]
        ax.barh(ys, values, height=height, color=SERIES[backend], label=SERIES_LABEL[backend],
                linewidth=0)
        for y, v in zip(ys, values):
            label = _percent(v)
            ax.text(v + 1.2, y, label, va="center", ha="left", fontsize=7.5,
                    color=INK_SECONDARY)
    ax.set_yticks(range(len(pairs)))
    ax.set_yticklabels([f"{RULE_LABEL[r]}  →  {OUTPUT_LABEL[o]}" for r, o in pairs])
    ax.invert_yaxis()
    ax.set_xlim(0, 112)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.set_xlabel("Patient types the rule applies to with at least one excluded item "
                  "in the output (gate switched off)")
    _hairline_grid(ax, "x")
    ax.tick_params(axis="y", length=0)
    ax.legend(loc="lower right", bbox_to_anchor=(1.0, 1.0), ncol=2, handlelength=1.2,
              borderaxespad=0.2)
    fig.text(0.01, 0.005,
             f"With the gate on: {on_total} excluded items in any output, over {patients} "
             "synthetic patient types and both rankers. Rule and output pairs not shown had none "
             "in either setting.", fontsize=7.5, color=INK_SECONDARY, ha="left", va="bottom",
             wrap=True)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    path = figures_dir / "gate_ablation.png"
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_plan_audit(results_dir: Path, figures_dir: Path, plt, backend: str = "ml") -> Path:
    patients = [r for r in _read(results_dir / "plan_audit_patients.csv") if r["backend"] == backend]
    days = _read(results_dir / "plan_audit_days.csv")
    days = [d for d in days if d["backend"] == backend]
    sodium = [float(d["sodium_mg"]) for d in days]
    energy = [float(d["energy_pct_of_target"]) for d in days]
    limit = float(patients[0]["sodium_limit_mg"])
    color = SERIES[backend]

    fig, axes = plt.subplots(1, 3, figsize=(10.2, 3.3), dpi=200,
                             gridspec_kw={"width_ratios": [1, 1, 1.15]})

    ax = axes[0]
    # 20 mg bins over every day, so a day over the limit would show
    width = 20.0
    start = width * (min(sodium) // width)
    stop = width * (max(max(sodium), limit) // width + 2)
    bins = [start + i * width for i in range(int((stop - start) / width) + 1)]
    counts, _, _ = ax.hist(sodium, bins=bins, color=color, edgecolor=SURFACE, linewidth=0.4)
    top = max(counts)
    ax.set_ylim(0, top * 1.16)
    ax.axvline(limit, color=INK, linewidth=1)
    ax.text(limit - (stop - start) * 0.015, top * 1.1, f"{limit:,.0f} mg limit", ha="right",
            va="center", fontsize=7.5, color=INK)
    over = sum(s > limit for s in sodium)
    ax.set_title("a  Sodium per planned day")
    ax.set_xlabel(f"Sodium, mg per day ({over} of {len(sodium):,} days over the limit)")
    ax.set_ylabel("Patient-days")
    _hairline_grid(ax, "y")

    ax = axes[1]
    ax.axvspan(90, 110, color=BAND, zorder=0)
    width = 2.0
    lo, hi = min(energy), max(energy)
    start = width * int(lo // width)
    bins = [start + i * width for i in range(int((hi - start) // width) + 2)]
    ax.hist(energy, bins=bins, color=color, edgecolor=SURFACE, linewidth=0.6, zorder=2)
    ax.axvline(100, color=INK, linewidth=1, zorder=3)
    ax.text(110, ax.get_ylim()[1] * 0.97, " ±10%", ha="left", va="top", fontsize=7.5,
            color=INK_SECONDARY)
    ax.set_title("b  Energy per planned day")
    ax.set_xlabel("Energy, % of the patient's target")
    ax.set_ylabel("Patient-days")
    _hairline_grid(ax, "y")

    ax = axes[2]
    stats = []
    for n in NUTRIENT_LABEL:
        # a blank cell: the patient's condition rules the target out
        values = [float(r[f"coverage_{n}"]) for r in patients if r.get(f"coverage_{n}")]
        if values:
            stats.append((n, _quantile(values, 0.1), _quantile(values, 0.5), _quantile(values, 0.9)))
    potassium = sum(bool(r.get("coverage_potassium_mg")) for r in patients)
    stats.sort(key=lambda s: s[2])
    for i, (n, p10, p50, p90) in enumerate(stats):
        ax.plot([p10, p90], [i, i], color=color, linewidth=2, solid_capstyle="round", zorder=2)
        ax.plot([p50], [i], marker="o", markersize=5.5, color=color,
                markeredgecolor=SURFACE, markeredgewidth=1.4, zorder=3)
    ax.axvline(100, color=INK, linewidth=1, zorder=1)
    ax.set_yticks(range(len(stats)))
    ax.set_yticklabels([NUTRIENT_LABEL[s[0]] for s in stats])
    ax.tick_params(axis="y", length=0)
    ax.set_title("c  Week's average day, by nutrient")
    ax.set_xlabel("% of daily target (dot: median; line: 10th-90th percentile)")
    ax.set_xscale("log")
    lo = min(s[1] for s in stats) / 1.3
    hi = max(s[3] for s in stats) * 1.3
    ax.set_xlim(lo, hi)
    ticks = [t for t in (10, 25, 50, 100, 200, 400, 800, 1600) if lo <= t <= hi]
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{t}%" for t in ticks])
    ax.minorticks_off()
    _hairline_grid(ax, "x")

    fig.text(0.01, 0.0, f"Week plans for {len(patients)} synthetic patient types, ranked by the "
             "trained models as shipped (the formula's plans are in plan_audit_*.csv). "
             "Folate counts only the foods whose own table reports it.\n"
             f"Potassium: the {potassium} types without kidney disease; the others have no "
             "potassium target.",
             fontsize=7.5, color=INK_SECONDARY, ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    path = figures_dir / "plan_audit.png"
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_all(results_dir: Path = RESULTS_DIR, figures_dir: Path = FIGURES_DIR) -> list[Path]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    _style(plt)
    figures_dir.mkdir(parents=True, exist_ok=True)
    return [plot_gate_ablation(results_dir, figures_dir, plt),
            plot_plan_audit(results_dir, figures_dir, plt)]


if __name__ == "__main__":
    for written in plot_all():
        print(f"wrote {written.relative_to(PROJECT_ROOT)}")
    sys.exit(0)
