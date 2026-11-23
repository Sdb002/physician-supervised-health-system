"""Write data/food/raw/folate_sources.csv: the folate each food table reports.

The compiled food file (Bangladeshi_Indian_Foods_Nutrition_700_antioxidants.csv)
has no folate column, although two of its three sources report folate:

  FCTB 2013  Food Composition Table for Bangladesh (Shaheen et al., INFS,
             University of Dhaka, 2013), vitamin table, column "Folate (mcg)"
             (TAGNAME FOL). Read from the PDF that FAO/INFOODS hosts:
             https://www.fao.org/fileadmin/templates/food_composition/documents/FCT_10_2_14_final_version.pdf
             The table is read by character position (pypdfium2): a value
             belongs to the folate column when its centre lies between the
             midpoints to the "Vitamin B6" and "Vitamin C" headers. Values are
             kept as printed: "Tr" is trace and "[15]" is the table's mark for
             an alternative analytical method or low quality; a blank is not
             reported.
  IFCT 2017  Indian Food Composition Tables (Longvah et al., National Institute
             of Nutrition, Hyderabad, 2017), "Total folates (B9)", read from
             the machine-readable copy in the `ifct2017` npm package, version
             2.1.2 (compositions/index.csv, grams per 100 g; written here in
             micrograms).
  USDA SR28  USDA National Nutrient Database for Standard Reference, Release
             28 (2015/2016), nutrient 435 "Folate, DFE":
             https://www.ars.usda.gov/ARSUserFiles/80400535/DATA/SR/sr28/dnload/sr28asc.zip
             The 23 USDA rows of the compiled file name FDC ids or no id, so
             each is matched to its SR28 food by description (USDA_ROWS).

Usage (downloads are not made by this script):
  .venv\\Scripts\\python.exe scripts\\extract_folate.py FCTB_PDF IFCT_COMPOSITIONS_CSV SR28_DIR

Output columns: source, code, food_no, folate_ug, reference. For FCTB and IFCT
rows `code` is the table's own food code, which the compiled file gives as
"Source Ref"; for USDA rows `code` is the SR28 NDB number and `food_no` the
compiled file's No.
"""

import csv
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUT = PROJECT_ROOT / "data" / "food" / "raw" / "folate_sources.csv"

# compiled-file No. -> SR28 NDB number (descriptions checked by hand)
USDA_ROWS = {
    278: "02001",  # Spices, allspice, ground
    279: "02002",  # Spices, anise seed
    281: "02003",  # Spices, basil, dried
    282: "02044",  # Basil, fresh
    284: "02005",  # Spices, caraway seed
    286: "02007",  # Spices, celery seed
    303: "02016",  # Spices, dill seed
    304: "02017",  # Spices, dill weed, dried (SR28 reports no folate)
    309: "02021",  # Spices, ginger, ground
    315: "02023",  # Spices, marjoram, dried
    317: "02024",  # Spices, mustard seed, ground
    321: "11291",  # Onions, spring or scallions (includes tops and bulb), raw
    322: "02027",  # Spices, oregano, dried
    323: "02028",  # Spices, paprika
    325: "02032",  # Spices, pepper, white
    328: "02036",  # Spices, rosemary, dried
    329: "02037",  # Spices, saffron
    330: "02038",  # Spices, sage, ground
    331: "11677",  # Shallots, raw
    334: "09322",  # Tamarinds, raw
    335: "02042",  # Spices, thyme, dried
    337: "02048",  # Vinegar, cider
    338: "02053",  # Vinegar, distilled
}

_CODE = re.compile(r"^\d\d_\d{4}$")
_VALUE = re.compile(r"^(\[?\d+(\.\d+)?\]?|Tr)$")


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


def fctb_folate(pdf_path: Path) -> list[dict]:
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument(str(pdf_path))
    found: dict[str, tuple[str, int]] = {}
    for number in range(len(pdf)):
        words = _words(pdf[number])
        folate = next((w for w in words if w["s"] == "Folate"), None)
        b6 = next((w for w in words if w["s"] == "B6"), None)
        vit_c = [w for w in words if w["s"] == "Vitamin" and folate and w["left"] > folate["right"]]
        if folate is None or b6 is None or not vit_c:
            continue  # not a page of the vitamin table (the retention factors use "Vit.")
        vit_c = min(vit_c, key=lambda w: w["left"])
        left = (_centre(b6) + _centre(folate)) / 2
        right = (_centre(folate) + _centre(vit_c)) / 2
        code = None
        for line in _lines(words):
            first = line[0]["s"]
            if _CODE.match(first):
                code = first
                found.setdefault(code, ("", number + 1))
            # the rows under each food give its SD/range and sample counts
            if code is None or first in ("SD", "n") or found[code][0]:
                continue
            for word in line:
                if left <= _centre(word) <= right and _VALUE.match(word["s"]):
                    found[code] = (word["s"], number + 1)
                    break
    return [{"source": "FCTB 2013", "code": code, "food_no": "", "folate_ug": value,
             "reference": f"FCTB 2013 PDF page {page}"}
            for code, (value, page) in sorted(found.items())]


def ifct_folate(compositions: Path) -> list[dict]:
    with open(compositions, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    out = []
    for row in rows:
        grams = row["folsum"].strip()
        out.append({"source": "IFCT 2017", "code": row["code"], "food_no": "",
                    "folate_ug": f"{float(grams) * 1e6:.2f}" if grams else "",
                    "reference": f"IFCT 2017 {row['code']} {row['name']} (ifct2017 npm 2.1.2)"})
    return out


def usda_folate(sr28: Path) -> list[dict]:
    descriptions, folate = {}, {}
    with open(sr28 / "FOOD_DES.txt", encoding="latin-1") as f:
        for line in f:
            fields = [x.strip("~") for x in line.rstrip("\r\n").split("^")]
            descriptions[fields[0]] = fields[2]
    with open(sr28 / "NUT_DATA.txt", encoding="latin-1") as f:
        for line in f:
            fields = line.split("^", 3)
            if fields[1].strip("~") == "435":
                folate[fields[0].strip("~")] = fields[2]
    return [{"source": "USDA SR28", "code": ndb, "food_no": str(no),
             "folate_ug": folate.get(ndb, ""),
             "reference": f"USDA SR28 {ndb} {descriptions[ndb]}"}
            for no, ndb in sorted(USDA_ROWS.items())]


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print(__doc__)
        return 2
    rows = [*fctb_folate(Path(argv[1])), *ifct_folate(Path(argv[2])), *usda_folate(Path(argv[3]))]
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["source", "code", "food_no", "folate_ug", "reference"])
        writer.writeheader()
        writer.writerows(rows)
    for source in ("FCTB 2013", "IFCT 2017", "USDA SR28"):
        mine = [r for r in rows if r["source"] == source]
        print(f"{source}: {len(mine)} foods, {sum(bool(r['folate_ug']) for r in mine)} with folate")
    print(f"wrote {OUT.relative_to(PROJECT_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
