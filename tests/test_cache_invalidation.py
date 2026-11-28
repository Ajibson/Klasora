"""Loaders must re-read a data file when it changes (hosts that hot-reload code keep module caches alive)."""

import os
import time

from klasora import data


def test_load_units_rereads_changed_file(tmp_path, monkeypatch):
    src = data.DATASETS["fixture"]
    f = tmp_path / "units.csv"
    f.write_text(src.read_text())
    monkeypatch.setitem(data.DATASETS, "fixture", f)
    first = data.load_units("fixture")
    assert "extra_col" not in first
    df = first.copy()
    df["extra_col"] = 1
    df.to_csv(f, index=False)
    future = time.time() + 5
    os.utime(f, (future, future))  # make sure the mtime changes even on coarse filesystems
    assert "extra_col" in data.load_units("fixture")
