"""Extract Tanzania Mainland government primary school tables by REGION from BEST 2022 (Regional Data).

Source: President's Office, Regional Administration and Local Government (PO-RALG), "Basic Education Statistics in
Tanzania (BEST) 2022: Regional Data" (438 pp.). File: data/raw/tz_best_2022/REGIONAL_BEST_2022.pdf
(Internet Archive copy of https://www.tamisemi.go.tz/storage/app/BEST/REGIONAL%20BEST%202022%20.pdf, 2024-11-24).

Tables (government schools; the region "Sub-Total" row after each region's councils):
  T2.1   number of primary schools (government)                    p.62
  T2.5   Standard I-VII enrolment by sex                           p.77
  T2.30  teachers and pupil-teacher ratio                          p.157
  T2.36  classrooms and pupil-classroom ratio                      p.180

Checks (the script stops if any fails): 26 region rows per table; region labels found in the text appear in the
same alphabetical order; boys + girls = total on every row; every column sums EXACTLY to the printed Grand Total;
enrolment is identical across T2.5, T2.30 and T2.36.

Run:  python scripts/extract_tz_best.py      (needs pdftotext from poppler)
"""

from __future__ import annotations

import csv
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "data" / "raw" / "tz_best_2022" / "REGIONAL_BEST_2022.pdf"
OUT = ROOT / "data" / "raw" / "manual" / "tz_best2022_region_primary_gov.csv"

REGIONS = ["Arusha", "Dar es Salaam", "Dodoma", "Geita", "Iringa", "Kagera", "Katavi", "Kigoma", "Kilimanjaro", "Lindi",
           "Manyara", "Mara", "Mbeya", "Morogoro", "Mtwara", "Mwanza", "Njombe", "Pwani", "Rukwa", "Ruvuma", "Shinyanga",
           "Simiyu", "Singida", "Songwe", "Tabora", "Tanga"]
PAGES = {"2.1": 62, "2.5": 77, "2.30": 157, "2.36": 180}


def _text() -> list[str]:
    return subprocess.run(["pdftotext", "-layout", str(PDF), "-"], capture_output=True, text=True,
                          check=True).stdout.splitlines()


def _section(lines: list[str], table: str) -> list[str]:
    head = re.compile(rf"^\s*Table {re.escape(table)}:")
    starts = [i for i, ln in enumerate(lines) if head.match(ln)]
    s = starts[1]  # starts[0] is the table of contents
    any_table = re.compile(r"^\s*Table \d+\.\d+:")
    e = next(i for i in range(s + 1, len(lines)) if any_table.match(lines[i]) and not head.match(lines[i]))
    return lines[s:e]


def _nums(line: str) -> list[int]:
    return [int(t.replace(",", "")) for t in re.findall(r"(?<![:\d])\d[\d,]*(?![.:\d])", line)]


def _rows(lines: list[str], table: str) -> tuple[list[list[int]], list[int]]:
    sec = _section(lines, table)
    sub = [_nums(ln) for ln in sec if re.search(r"sub[\s-]*total", ln, re.I)]
    grand = [_nums(ln) for ln in sec if re.search(r"grand total", ln, re.I)]
    grand = [g for g in grand if g][-1]
    labels = []
    for ln in sec:
        s = ln.strip().upper()
        hit = next((r for r in REGIONS if s == r.upper()), None)
        if hit and hit not in labels:
            labels.append(hit)
    assert len(sub) == 26, f"T{table}: {len(sub)} region rows"
    assert labels == [r for r in REGIONS if r in labels], f"T{table}: region labels out of order: {labels}"
    return sub, grand


def main() -> None:
    lines = _text()
    s21, g21 = _rows(lines, "2.1")
    s25, g25 = _rows(lines, "2.5")
    s230, g230 = _rows(lines, "2.30")
    s236, g236 = _rows(lines, "2.36")
    # Column positions (integers only; ratios such as 1:51 and percentages are skipped by _nums)
    schools = [r[0] for r in s21]
    enrol_m, enrol_f, enrol = [r[14] for r in s25], [r[15] for r in s25], [r[16] for r in s25]
    teachers = [r[-2] for r in s230]
    t_enrol = [r[0] for r in s230]
    classrooms = [r[-1] for r in s236]
    c_enrol = [r[2] for r in s236]

    assert all(m + f == t for m, f, t in zip(enrol_m, enrol_f, enrol)), "boys + girls != total"
    assert enrol == t_enrol == c_enrol, "enrolment differs between T2.5, T2.30 and T2.36"
    checks = {"schools": (sum(schools), g21[0]), "enrol_m": (sum(enrol_m), g25[-3]), "enrol_f": (sum(enrol_f), g25[-2]),
              "enrol": (sum(enrol), g25[-1]), "teachers": (sum(teachers), g230[-2]),
              "classrooms": (sum(classrooms), g236[-1])}
    for k, (got, printed) in checks.items():
        assert got == printed, f"{k}: sum {got:,} != printed grand total {printed:,}"
        print(f"  {k:10s} {got:>12,} = printed grand total")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["region", "schools_gov", "enrol_m", "enrol_f", "enrol", "teachers", "classrooms", "source_id",
                    "page_or_table", "vintage"])
        for i, r in enumerate(REGIONS):
            w.writerow([r, schools[i], enrol_m[i], enrol_f[i], enrol[i], teachers[i], classrooms[i], "TZ_BEST_2022",
                        f"T2.1 p.{PAGES['2.1']}; T2.5 p.{PAGES['2.5']}; T2.30 p.{PAGES['2.30']}; T2.36 p.{PAGES['2.36']}"
                        " (government schools, region sub-totals)", "2022"])
    print(f"wrote {OUT.relative_to(ROOT)} (26 regions)")


if __name__ == "__main__":
    main()
