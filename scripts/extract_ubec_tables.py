"""Extract extra state tables from the UBEC 2022 Digest PDF text layer (no manual retyping).

Writes data/raw/manual/ubec_digest_2022_extended.csv, one row per state, and verifies every column
against the national row printed in the Digest. Requires pdfplumber (requirements-dev.txt).

Tables (printed page numbers = PDF page numbers in this file):
  1.3 (pp.9-10)   JSS-age population 12-14, by sex
  1.4 (pp.11-12)  enrolment by level (primary, JSS) and sex
  3.3 (p.18)      JSS classrooms (total, good, bad, streams)
  4.6 (pp.27-28)  primary enrolment by class: Primary 6
  4.8 (pp.31-32)  JSS enrolment by class: JSS 1
  5.1 (pp.34-35)  learners who completed Primary 6 in 2021
  6.16 (pp.68-69) JSS teachers
  8.3 (pp.116-117) JSS learner instructional materials: Basic Science & Technology and Social Studies books
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd
import pdfplumber

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "data/raw/ubec_digest_2022/2022-Digest-of-Public-Schools.pdf"
OUT = ROOT / "data/raw/manual/ubec_digest_2022_extended.csv"

ROW = re.compile(r"^([A-Za-z][A-Za-z .\-]*?)\s+((?:[\d,]+|-)(?:\s+(?:[\d,]+|-))+)\s*$")
STATES = ["Abia", "Adamawa", "Akwa Ibom", "Anambra", "Bauchi", "Bayelsa", "Benue", "Borno", "Cross River", "Delta",
          "Ebonyi", "Edo", "Ekiti", "Enugu", "FCT", "Gombe", "Imo", "Jigawa", "Kaduna", "Kano", "Katsina", "Kebbi",
          "Kogi", "Kwara", "Lagos", "Nasarawa", "Niger", "Ogun", "Ondo", "Osun", "Oyo", "Plateau", "Rivers", "Sokoto",
          "Taraba", "Yobe", "Zamfara"]
_KEY = {re.sub(r"[^a-z]", "", s.lower()): s for s in STATES}
_KEY.update({"federalcapitalterritory": "FCT", "fct": "FCT", "national": "NATIONAL", "nationall": "NATIONAL",
             "total": "NATIONAL"})


def norm(name: str) -> str | None:
    return _KEY.get(re.sub(r"[^a-z]", "", name.lower()))


NUMS_ONLY = re.compile(r"^((?:[\d,]+|-)(?:\s+(?:[\d,]+|-))+)\s*$")
NAME_ONLY = re.compile(r"^[A-Za-z][A-Za-z .\-]*$")


def _nums(s: str) -> list[float]:
    return [0.0 if t == "-" else float(t.replace(",", "")) for t in s.split()]


def rows(pdf, pages: list[int], ncols: int) -> dict[str, list[float]]:
    """Parse 'STATE n n n ...' rows. Handles names wrapped across lines in the PDF:
    'AKWA-' / 'IBOM 1 2 3'  and  'CROSS' / '1 2 3' / 'RIVER'."""
    out = {}
    for p in pages:
        frag, pending = "", None
        for line in (pdf.pages[p - 1].extract_text() or "").splitlines():
            line = line.strip()
            if NAME_ONLY.match(line):
                if pending is not None and norm(frag + " " + line):
                    out[norm(frag + " " + line)] = pending
                    frag, pending = "", None
                else:
                    frag = line if not frag.endswith("-") else frag + line
                continue
            if (m := NUMS_ONLY.match(line)) and frag:
                nums = _nums(m.group(1))
                pending = nums if len(nums) == ncols else None
                continue
            m = ROW.match(line)
            if not m:
                frag, pending = "", None
                continue
            st = norm(m.group(1)) or (norm(frag + m.group(1)) if frag else None)
            nums = _nums(m.group(2))
            if st and len(nums) == ncols:
                out[st] = nums
            frag, pending = "", None
    return out


# table id -> (pages, number of numeric columns, {output column: index})
SPEC = {
    "1.3": ([9, 10], 15, {"pop_12_14_male": 3, "pop_12_14_female": 4, "pop_12_14": 5}),
    "1.4": ([11, 12], 12, {"pry_enrol_male": 3, "pry_enrol_female": 4, "jss_enrol_male": 6, "jss_enrol_female": 7,
                           "jss_enrol": 8}),
    "3.3": ([18], 10, {"jss_classrooms": 0, "jss_classrooms_good": 4, "jss_classrooms_bad": 8}),
    "4.6": ([27, 28], 21, {"p6_enrol_2022": 17}),
    "4.8": ([31, 32], 12, {"jss1_enrol_2022": 2, "jss1_enrol_2022_male": 0, "jss1_enrol_2022_female": 1}),
    "5.1": ([34, 35], 21, {"p6_completed_2021_male": 0, "p6_completed_2021_female": 1, "p6_completed_2021": 2}),
    "6.16": ([68, 69], 9, {"jss_teachers": 8}),
    "8.3": ([116, 117], 15, {"jss_basic_sci_books": None, "jss_social_studies_books": None}),
}
SUM_IDX = {"jss_basic_sci_books": [2, 7, 12], "jss_social_studies_books": [3, 8, 13]}  # JSS 1+2+3


def main() -> int:
    data: dict[str, dict[str, float]] = {s: {} for s in STATES + ["NATIONAL"]}
    problems = []
    with pdfplumber.open(PDF) as pdf:
        for tid, (pages, ncols, cols) in SPEC.items():
            got = rows(pdf, pages, ncols)
            missing = [s for s in STATES if s not in got]
            if missing:
                problems.append(f"Table {tid}: no row parsed for {missing}")
            for st, nums in got.items():
                for col, idx in cols.items():
                    data[st][col] = sum(nums[i] for i in SUM_IDX[col]) if idx is None else nums[idx]
    df = pd.DataFrame.from_dict(data, orient="index")
    df.index.name = "state"
    states, nat = df.loc[STATES], df.loc["NATIONAL"] if "NATIONAL" in df.index else None
    check = {}
    for c in df.columns:
        printed = nat[c] if nat is not None and pd.notna(nat.get(c)) else None
        total = states[c].sum()
        check[c] = (total, printed, None if printed is None else int(total - printed))
    df = states.reset_index()
    df["source_id"] = "UBEC_DIGEST_2022"
    df["page_or_table"] = "T1.3 pp9-10; T1.4 pp11-12; T3.3 p18; T4.6 pp27-28; T4.8 pp31-32; T5.1 pp34-35; T6.16 pp68-69; T8.3 pp116-117"
    df["vintage"] = "2022 school year (P6 completers: 2021)"
    df.to_csv(OUT, index=False)
    print(f"wrote {OUT} ({len(df)} rows, {len(df.columns)} cols)")
    for c, (t, p, d) in check.items():
        flag = "OK" if d == 0 else ("no national row" if p is None else f"DIFF {d:+,}")
        printed_s = "–" if p is None else f"{p:,.0f}"
        print(f"  {c:<28} sum {t:>14,.0f}  printed {printed_s:>14}  {flag}")
    for p in problems:
        print("  !!", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
