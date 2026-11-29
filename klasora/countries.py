"""Country registry: everything that differs between countries lives here, so the model, optimiser and app read it
instead of hard-coding Nigeria. A country is selected through its data LEVEL (each level belongs to one country), so
the app stays session-safe: every page already passes the level around.

Adding a country = a processed unit table in the klasora.schema contract + boundaries + an entry below.
"""

from __future__ import annotations

from dataclasses import replace

from klasora.config import PARAMS, Param

COUNTRIES: dict[str, dict] = {
    "NG": {
        "name": "Nigeria", "short": "Nigeria", "benchmark_entity": "Nigeria", "flag": "🇳🇬",
        "levels": ["state", "lga", "jss"], "primary_level": "state",
        "unit": "state", "units": "states", "subunit": "LGA",
        "currency": "₦", "currency_code": "NGN",
        "zones": {"NC": "North-Central", "NE": "North-East", "NW": "North-West", "SE": "South-East",
                  "SS": "South-South", "SW": "South-West"},
        "source_short": "UBEC 2022 · MICS 2021", "oos_source": "MICS 2021 state rates × 2022 population aged 6–11",
        "school_age": "6–11", "authority": "UBEC · SUBEB",
        "params": {},  # Nigeria uses the defaults in klasora.config
    },
    "TZ": {
        "name": "Tanzania (Mainland)", "short": "Tanzania", "benchmark_entity": "Tanzania", "flag": "🇹🇿",
        "levels": ["tz_region"], "primary_level": "tz_region",
        "unit": "region", "units": "regions", "subunit": "council",
        "currency": "TSh", "currency_code": "TZS",
        "zones": {"WES": "Western", "NTH": "Northern", "CEN": "Central", "SHL": "Southern Highlands", "LAK": "Lake",
                  "EAS": "Eastern", "STH": "Southern", "SWH": "South West Highlands"},
        "source_short": "BEST 2022 · DHS 2022",
        "oos_source": "DHS 2022 regional attendance × 2022 population aged 7–13",
        "school_age": "7–13", "authority": "PO-RALG · councils", "source_id": "TZ_BEST_2022",
        "params": {
            "target_ltr": (45, "SOURCED", "Tanzania primary pupil-teacher standard 1:45 (BEST 2022, note to T2.30).",
                           40, 50),
            "target_lcr": (45, "SOURCED", "Tanzania pupil-classroom standard 1:45 (BEST 2022, note to T2.36).",
                           40, 50),
            "cost_classroom": (25.0, "ASSUMPTION", "TSh million. District budget statements under the BOOST "
                               "programme cite about TSh 20-25m per classroom (press reports, 2022/23); no national "
                               "unit cost found.", 20.0, 30.0),
            "cost_teacher_year": (6.5, "ASSUMPTION", "TSh million/year. Unofficial 2022 scale: TGTS B1 basic "
                                  "TSh 419,000/month, C1 TSh 530,000; plus employer costs. No official scale obtained.",
                                  5.0, 9.0),
            "cost_redeploy": (0.5, "ASSUMPTION", "TSh million; relocation allowance, team assumption.", 0.2, 1.0),
            "cost_repair": (8.0, "ASSUMPTION", "TSh million; about a third of the build assumption.", 5.0, 12.0),
        },
    },
}

LEVEL_COUNTRY = {lvl: code for code, c in COUNTRIES.items() for lvl in c["levels"]} | {"fixture": "NG"}


def country_of(level: str) -> str:
    return LEVEL_COUNTRY.get(level, "NG")


def country(level_or_code: str) -> dict:
    code = level_or_code if level_or_code in COUNTRIES else country_of(level_or_code)
    return {"code": code, **COUNTRIES[code]}


def country_params(level: str) -> dict[str, Param]:
    """PARAMS with this country's norms and unit costs (costs in that country's currency, millions)."""
    out = dict(PARAMS)
    for key, (value, status, note, low, high) in COUNTRIES[country_of(level)]["params"].items():
        out[key] = replace(out[key], value=float(value), status=status, note=note, low=low, high=high,
                           source_id=COUNTRIES[country_of(level)].get("source_id") if status == "SOURCED" else None,
                           unit=out[key].unit.replace("NGN", COUNTRIES[country_of(level)]["currency_code"]))
    return out


def zone_names(level: str) -> dict[str, str]:
    return COUNTRIES[country_of(level)]["zones"]


def all_zones() -> set[str]:
    return {z for c in COUNTRIES.values() for z in c["zones"]}
