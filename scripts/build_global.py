"""Subset the World Bank WDI download into data/processed/global_wdi.csv for the app and notebook 00.

Source: World Bank World Development Indicators API (CC BY 4.0), fetched to data/raw/wdi/wdi_education.csv
(see WDI section in data/SOURCES.md). Aggregates: WLD World, SSF Sub-Saharan Africa, SAS South Asia,
LMC lower-middle income; NGA Nigeria where available (several Nigeria series stop in 2010 and are flagged).
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "wdi" / "wdi_education.csv"
OUT = ROOT / "data" / "processed" / "global_wdi.csv"

KEEP = {
    "SE.PRM.CMPT.ZS": "Primary completion rate (%)",
    "SE.SEC.CMPT.LO.ZS": "Lower secondary completion rate (%)",
    "SE.LPV.PRIM": "Learning poverty (%)",
    "SE.ENR.PRIM.FM.ZS": "Gender parity index, primary enrolment",
    "SE.ENR.SECO.FM.ZS": "Gender parity index, secondary enrolment",
    "HD.HCI.LAYS": "Learning-adjusted years of schooling",
}
NAMES = {"WLD": "World", "SSF": "Sub-Saharan Africa", "SAS": "South Asia", "LMC": "Lower-middle income",
         "NGA": "Nigeria"}

if __name__ == "__main__":
    w = pd.read_csv(RAW)
    w = w[w["indicator_code"].isin(KEEP) & w["country_code"].isin(NAMES)].copy()
    w["indicator"] = w["indicator_code"].map(KEEP)
    w["area"] = w["country_code"].map(NAMES)
    w["source_id"] = "WDI_EDU"
    w = w[["area", "country_code", "indicator", "indicator_code", "year", "value", "source_id"]].sort_values(
        ["indicator_code", "country_code", "year"])
    w.to_csv(OUT, index=False)
    print(f"wrote {OUT} ({len(w)} rows)")
