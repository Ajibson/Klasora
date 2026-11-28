"""Flag numbers in an agent answer that do not appear in that turn's tool outputs.

This is a warning system, not a blocker: answers legitimately round ("about 1.2 million"),
convert units (NGN million -> billion) or turn shares into percentages. We normalise those
cases and report anything left unmatched so a human can check it.
"""

from __future__ import annotations

import json
import re

_NUM = re.compile(
    r"(?<![\w.])(?P<num>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)\s*(?P<suffix>%|percent|million|billion|bn|m\b|k\b|thousand)?",
    re.IGNORECASE,
)
_SCALE = {"million": 1e6, "m": 1e6, "billion": 1e9, "bn": 1e9, "k": 1e3, "thousand": 1e3}


def extract_numbers(text: str) -> list[tuple[str, float, str]]:
    out = []
    for m in _NUM.finditer(text):
        raw = m.group(0).strip()
        val = float(m.group("num").replace(",", ""))
        suffix = (m.group("suffix") or "").lower()
        out.append((raw, val, suffix))
    return out


def _collect(obj, acc: list[float]) -> None:
    if isinstance(obj, bool):
        return
    if isinstance(obj, (int, float)):
        acc.append(float(obj))
        if obj < 0:
            acc.append(-float(obj))  # "a gap of 11.8 points" quoted from -11.84
    elif isinstance(obj, dict):
        for v in obj.values():
            _collect(v, acc)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            _collect(v, acc)
    elif isinstance(obj, str):
        for _, v, s in extract_numbers(obj):
            acc.append(v)
            if s in _SCALE:
                acc.append(v * _SCALE[s])  # "per 1k" in a tool string == "per 1,000" in an answer


def _close(a: float, b: float) -> bool:
    if a == b:
        return True
    if b == 0:
        return abs(a) < 1e-9
    return abs(a - b) / abs(b) <= 0.051  # allows rounding to 2 significant figures


def _candidates(val: float, suffix: str) -> list[float]:
    """All the source values a stated number could correspond to."""
    c = [val]
    if suffix in _SCALE:
        c.append(val * _SCALE[suffix])
        # tool costs are in NGN million: "₦1.2 billion" == 1,200 (million)
        c.append(val * _SCALE[suffix] / 1e6)
    if suffix in ("%", "percent"):
        c.append(val / 100)
    return c


def check_numbers(answer: str, tool_outputs: list) -> list[str]:
    """Return the raw strings of numbers in `answer` that match nothing in `tool_outputs`."""
    pool: list[float] = []
    _collect(json.loads(json.dumps(tool_outputs, default=str)), pool)
    unmatched = []
    for raw, val, suffix in extract_numbers(answer):
        if val <= 12 and not suffix:   # list numbering, "top 5", small counts
            continue
        if 1990 <= val <= 2035 and not suffix:  # years
            continue
        if any(_close(c, p) for c in _candidates(val, suffix) for p in pool):
            continue
        unmatched.append(raw)
    return unmatched
