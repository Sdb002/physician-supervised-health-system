"""Write data/food/raw/fctb_printed.csv: what FCTB 2013 itself prints for each food.

  FCTB 2013  Food Composition Table for Bangladesh (Shaheen et al., INFS,
             University of Dhaka, 2013), read from the PDF that FAO/INFOODS
             hosts:
             https://www.fao.org/fileadmin/templates/food_composition/documents/FCT_10_2_14_final_version.pdf

Why this file exists. FCTB prints each food in three tables: energy and
macronutrients, minerals, vitamins. The compiled food file
(Bangladeshi_Indian_Foods_Nutrition_700_antioxidants.csv) dropped a food's row
of a table when one cell of it is blank, and 22 complete mineral rows too, and
filled some of what it dropped from another food table. Mola, for example, has
no copper value in FCTB, so the compiled file left its 767 mg of calcium out.
scripts/convert_datasets.py (correction 7) restores what the book prints from
this file.

The PDF is read by character position (pypdfium2). A page holds one or more
tables; each starts at the line that begins with "Code", and a value belongs to
the column whose header is nearest to its centre. Only the food's own values
are read (its line, or the next one where a long name pushes them down): the
lines under them give the SD or range and the number of samples (n), and that
n is kept, since n = 1 marks a single sample. Cells are written as
printed: "Tr" is trace, "[2680]" is the table's mark for an alternative
analytical method or low quality, and an empty cell is one the table leaves
blank ("missing values", printed p. xxiii). Only the brackets the table puts
around every calculated energy value are left out.

Usage (the download is not made by this script):
  .venv\\Scripts\\python.exe scripts\\extract_fctb.py FCTB_PDF

Output columns: code; one column per nutrient, headed as in the compiled file;
n_minerals and n_vit_a, the sample counts printed for the five minerals the app
uses and for vitamin A; page_macros, page_minerals and page_vitamins, pages of
the PDF. Checked when it is written: every one of the 381 foods is in each of
the three tables once; the water, protein, fat, carbohydrate, fibre and ash of
a food add up to about 100 g, and vitamin A equals retinol + beta-carotene
equivalents / 12, where the table prints all of them.
"""

import csv
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUT = PROJECT_ROOT / "data" / "food" / "raw" / "fctb_printed.csv"
FOODS = 381

MACROS = ["Energy (kcal)", "Water (g)", "Protein (g)", "Fat (g)", "Carbohydrate (g)",
          "Dietary Fibre (g)", "Ash (g)"]
MINERALS = {"Ca": "Calcium (mg)", "Fe": "Iron (mg)", "Mg": "Magnesium (mg)", "P": "Phosphorus (mg)",
            "K": "Potassium (mg)", "Na": "Sodium (mg)", "Zn": "Zinc (mg)", "Cu": "Copper (mg)"}
VITAMINS = ["Vit A (ug RAE)", "Retinol (ug)", "Beta-Carotene Eq (ug)", "Vit D (ug)", "Vitamin E (mg)",
            "Thiamin B1 (mg)", "Riboflavin B2 (mg)", "Niacin (mg)", "Vit B6 (mg)", "Folate (ug)", "Vit C (mg)"]
COUNTED = ["Calcium (mg)", "Iron (mg)", "Zinc (mg)", "Sodium (mg)", "Potassium (mg)"]
COLUMNS = ["code", *MACROS, *MINERALS.values(), *VITAMINS, "n_minerals", "n_vit_a",
           "page_macros", "page_minerals", "page_vitamins"]

_CODE = re.compile(r"^\d\d_\d{4}$")
_VALUE = re.compile(r"^(\[?\d+(\.\d+)?\]?|\(\d+\)|Tr)$")
_COUNT = re.compile(r"^\d+$")


def _words(page) -> list[dict]:
    """The page's words with their boxes. Loose character boxes (advance
    widths) keep a number like "11" in one word."""
    text = page.get_textpage()
    words, current = [], None
    for i in range(text.count_chars()):
        ch = text.get_text_range(i, 1)
        if not ch or ch.isspace():
            if current:
                words.append(current)
            current = None
            continue
        left, bottom, right, top = text.get_charbox(i, loose=True)
        if current and abs(bottom - current["bottom"]) < 2.5 and left - current["right"] < 1.5:
            current["s"] += ch
            current["right"] = max(current["right"], right)
        else:
            if current:
                words.append(current)
            current = {"s": ch, "left": left, "right": right, "bottom": bottom}
    if current:
        words.append(current)
    return words


def _lines(words: list[dict]) -> list[list[dict]]:
    """Words grouped into lines, top of the page first, each left to right."""
    lines: list[dict] = []
    for word in sorted(words, key=lambda w: -w["bottom"]):
        for line in lines:
            if abs(line["bottom"] - word["bottom"]) < 2.5:
                line["words"].append(word)
                break
        else:
            lines.append({"bottom": word["bottom"], "words": [word]})
    return [sorted(line["words"], key=lambda w: w["left"])
            for line in sorted(lines, key=lambda line: -line["bottom"])]


def _centre(word: dict) -> float:
    return (word["left"] + word["right"]) / 2


def _joined(line: list[dict]) -> list[dict]:
    """A line whose touching words are one word. The PDF draws some numbers
    in two pieces ("22" and "7" for 227, "[14.4" and "]")."""
    out: list[dict] = []
    for word in line:
        if out and word["left"] - out[-1]["right"] < 0.5 and re.fullmatch(r"[\d.\[\]]+", out[-1]["s"] + word["s"]):
            out[-1] = {**out[-1], "s": out[-1]["s"] + word["s"], "right": word["right"]}
        else:
            out.append(word)
    return out


def _columns(header: list[dict]) -> tuple[str, list[tuple[str, float]]] | None:
    """The table a header belongs to and its (column, centre) pairs, left to
    right; None for the tables of the annexes."""
    words = sorted(header, key=lambda w: w["left"])
    said = [w["s"] for w in words]

    def between(first: str, last: str, after: float = 0.0) -> float:
        start = next(w for w in words if w["s"] == first and w["left"] >= after)
        end = next(w for w in words if w["s"].startswith(last) and w["left"] > start["left"])
        return (start["left"] + end["right"]) / 2

    def middle(*names: str) -> float:
        """The middle of these words, which stand side by side or stacked."""
        boxes = [next(w for w in words if w["s"] == name) for name in names]
        return (min(w["left"] for w in boxes) + max(w["right"] for w in boxes)) / 2

    def with_unit(word: str) -> float:
        start = next(w for w in words if w["s"] == word)
        unit = min((w for w in words if w["s"] == "(g)"), key=lambda w: abs(_centre(w) - _centre(start)))
        return (min(start["left"], unit["left"]) + max(start["right"], unit["right"])) / 2

    if {"Energy", "(kcal)", "kJ", "Water", "Protein", "Fat", "Carbohydrate", "dietary", "Ash"} <= set(said):
        # kJ keeps its values out of the kcal column; it is not written
        return "macros", list(zip(["Energy (kcal)", "kJ", *MACROS[1:]], [
            middle("(kcal)"), middle("kJ"), middle("Water"), middle("Protein"), with_unit("Fat"),
            middle("Carbohydrate"), middle("Total", "dietary"), with_unit("Ash")], strict=True))
    if set(MINERALS) <= set(said) and said.count("(mg)") >= len(MINERALS):
        return "minerals", [(name, between(symbol, "(mg)")) for symbol, name in MINERALS.items()]
    if {"Retinol", "Thiamin", "Riboflavin", "Folate", "Niacin"} <= set(said) and said.count("Vitamin") == 5:
        a, d, e, b6, c = (w["left"] for w in words if w["s"] == "Vitamin")
        beta = _centre(next(w for w in words if w["s"].startswith("Beta")))
        centres = [middle("Vitamin"), middle("Retinol"), beta,
                   between("Vitamin", "D", d), between("Vitamin", "E", e), middle("Thiamin"),
                   middle("Riboflavin"), middle("Niacin"), between("Vitamin", "B6", b6), middle("Folate"),
                   between("Vitamin", "C", c)]
        return "vitamins", list(zip(VITAMINS, centres, strict=True))
    return None


def _cells(line: list[dict], columns: list[tuple[str, float]], wanted: re.Pattern) -> dict[str, str]:
    """column -> the printed cell, for the words of one line that sit in a
    column of the table (the food's name stands to the left of them)."""
    half = (columns[1][1] - columns[0][1]) / 2
    out: dict[str, str] = {}
    for word in line:
        name, centre = min(columns, key=lambda c: abs(c[1] - _centre(word)))
        if abs(centre - _centre(word)) > half + 5 or not wanted.match(word["s"]):
            continue
        if name in out:
            raise SystemExit(f"two values in one cell: {name} {out[name]} and {word['s']} in "
                             + " ".join(w["s"] for w in line))
        out[name] = word["s"]
    return out


def read_tables(pdf_path: Path) -> dict[str, dict[str, dict]]:
    """food code -> table -> {"page", "cells", "n"}"""
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument(str(pdf_path))
    foods: dict[str, dict[str, dict]] = {}
    for number in range(len(pdf)):
        lines = [_joined(line) for line in _lines(_words(pdf[number]))]
        header: list[dict] = []
        table = entry = None
        for i, line in enumerate(lines):
            first = line[0]["s"]
            if _CODE.match(first):
                header = []
                if table is None:
                    continue
                kind, columns = table
                if kind in foods.setdefault(first, {}):
                    raise SystemExit(f"{first} has two rows in the {kind} table")
                entry = foods[first][kind] = {"page": number + 1, "cells": _cells(line[1:], columns, _VALUE), "n": {}}
            elif first in ("n", "N"):
                if entry is not None:
                    entry["n"], entry = _cells(line[1:], table[1], _COUNT), None
                header = []
            elif first == "SD":
                header = []
            else:
                if entry is not None and not entry["cells"] and not (i == len(lines) - 1 and len(line) == 1):
                    # a long name pushes the values to the line under the code;
                    # a number alone at the foot of the page is the page number
                    entry["cells"] = _cells(line, table[1], _VALUE)
                header += line
                if first == "Code":
                    # the header's last line, the units, may stand under this one
                    below = lines[i + 1] if i + 1 < len(lines) and not _CODE.match(lines[i + 1][0]["s"]) else []
                    table, entry = _columns(header + below), None
    return foods


def _number(cell: str) -> float | None:
    cell = cell.strip("[]")
    return None if not cell else 0.0 if cell == "Tr" else float(cell)


def rows(foods: dict[str, dict[str, dict]]) -> list[dict]:
    out = []
    for code, tables in sorted(foods.items()):
        if set(tables) != {"macros", "minerals", "vitamins"}:
            raise SystemExit(f"{code} is only in the {', '.join(tables)} table")
        macros, minerals, vitamins = (tables[t] for t in ("macros", "minerals", "vitamins"))
        energy = macros["cells"].get("Energy (kcal)", "").strip("()")
        out.append({
            "code": code, **{c: "" for c in COLUMNS[1:]},
            **{c: macros["cells"].get(c, "") for c in MACROS}, "Energy (kcal)": energy,
            **minerals["cells"], **vitamins["cells"],
            "n_minerals": "/".join(minerals["n"].get(c, "") for c in COUNTED).strip("/"),
            "n_vit_a": vitamins["n"].get("Vit A (ug RAE)", vitamins["n"].get("Retinol (ug)", "")),
            "page_macros": macros["page"], "page_minerals": minerals["page"],
            "page_vitamins": vitamins["page"]})
    if len(out) != FOODS:
        raise SystemExit(f"{len(out)} foods, expected {FOODS}")
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    out = rows(read_tables(Path(argv[1])))
    checked = summed = 0
    for row in out:
        parts = [_number(row[c]) for c in MACROS[1:]]
        if None not in parts:
            summed += 1
            if not 97 <= sum(parts) <= 103:
                print(f"  {row['code']}: water, macronutrients and ash add up to {sum(parts):.1f} g")
        vit_a, retinol, beta = (_number(row[c]) for c in ("Vit A (ug RAE)", "Retinol (ug)", "Beta-Carotene Eq (ug)"))
        if None in (vit_a, retinol, beta):
            continue
        checked += 1
        if abs(vit_a - (retinol + beta / 12)) > max(1.5, 0.03 * vit_a):
            print(f"  vitamin A of {row['code']}: printed {vit_a:g}, retinol + beta-carotene / 12 = "
                  f"{retinol + beta / 12:.1f}")
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(out)
    for name, columns in (("macronutrient", MACROS), ("mineral", MINERALS.values()), ("vitamin", VITAMINS)):
        print(f"{name} table: {sum(all(row[c] for c in columns) for row in out)} of {len(out)} foods have every cell")
    print(f"the parts of {summed} foods were added up; vitamin A is printed for "
          f"{sum(bool(row['Vit A (ug RAE)']) for row in out)}, checked against its parts for {checked}")
    print(f"wrote {OUT.relative_to(PROJECT_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
