"""Integrity of the real (state) and modelled (LGA) data layers."""

import pandas as pd

from klasora.data import load_units

COLS = ["learners", "teachers", "classrooms", "oos", "primary_age_pop"]


def test_state_layer_is_published_not_modelled():
    s = load_units("state")
    assert len(s) == 37 and not s["is_modelled"].any()
    assert s["unit_id"].str.match(r"^NG-[A-Z]{2}$").all()


def test_lga_layer_is_flagged_and_preserves_state_totals():
    s = load_units("state").set_index("state_name")
    lga = load_units("lga")
    assert len(lga) == 774
    assert lga["is_modelled"].all()
    assert lga["learners_source"].str.startswith("modelled:").all()
    sums = lga.groupby("state_name")[COLS].sum()
    pd.testing.assert_frame_equal(sums.sort_index(), s.loc[sums.index, COLS].sort_index(), check_names=False)
