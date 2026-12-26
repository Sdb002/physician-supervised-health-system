"""Write data/food/raw/folate_sources.csv: the folate each food table reports.

The compiled food file (Bangladeshi_Indian_Foods_Nutrition_700_antioxidants.csv)
has no folate column, although two of its three sources report folate:

  FCTB 2013  Food Composition Table for Bangladesh (Shaheen et al., INFS,
             University of Dhaka, 2013), vitamin table, column "Folate (mcg)"
             (TAGNAME FOL), taken from data/food/raw/fctb_printed.csv, which
             scripts/extract_fctb.py reads from the PDF. Values are kept as
             printed: "Tr" is trace and "[15]" is the table's mark for an
             alternative analytical method or low quality; a blank is not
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

Usage (downloads are not made by this script; "-" in place of one keeps that
table's rows as they stand in the file):
  .venv\\Scripts\\python.exe scripts\\extract_folate.py IFCT_COMPOSITIONS_CSV SR28_DIR

Output columns: source, code, food_no, folate_ug, reference. For FCTB and IFCT
rows `code` is the table's own food code, which the compiled file gives as
"Source Ref"; for USDA rows `code` is the SR28 NDB number and `food_no` the
compiled file's No.
"""

import csv
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUT = PROJECT_ROOT / "data" / "food" / "raw" / "folate_sources.csv"
FCTB = PROJECT_ROOT / "data" / "food" / "raw" / "fctb_printed.csv"
COLUMNS = ["source", "code", "food_no", "folate_ug", "reference"]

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


def _read(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def kept(source: str) -> list[dict]:
    """One table's rows as they stand in the file."""
    return [r for r in _read(OUT) if r["source"] == source]


def fctb_folate() -> list[dict]:
    """The folate column of the printed book. Until engine 0.18.0 this script
    read the PDF itself and searched whole pages for the column: on PDF page
    76, which holds three tables, it took five foods' folate from the fibre
    column of the first."""
    return [{"source": "FCTB 2013", "code": row["code"], "food_no": "",
             "folate_ug": row["Folate (ug)"],
             "reference": f"FCTB 2013 PDF page {row['page_vitamins']}"}
            for row in _read(FCTB)]


def ifct_folate(compositions: Path) -> list[dict]:
    out = []
    for row in _read(compositions):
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
    if len(argv) != 3:
        print(__doc__)
        return 2
    rows = [*fctb_folate(),
            *(kept("IFCT 2017") if argv[1] == "-" else ifct_folate(Path(argv[1]))),
            *(kept("USDA SR28") if argv[2] == "-" else usda_folate(Path(argv[2])))]
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    for source in ("FCTB 2013", "IFCT 2017", "USDA SR28"):
        mine = [r for r in rows if r["source"] == source]
        print(f"{source}: {len(mine)} foods, {sum(bool(r['folate_ug']) for r in mine)} with folate")
    print(f"wrote {OUT.relative_to(PROJECT_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
