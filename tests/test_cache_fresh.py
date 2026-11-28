"""The offline demo must never show recorded text that no longer matches the tools.

If this fails after a change to data, parameters or tools, re-record:  python scripts/record_demo_cache.py
"""

import pytest

from klasora.agent.replay import load_cache, replay

ENTRIES = load_cache()


@pytest.mark.skipif(not ENTRIES, reason="no demo cache recorded yet")
@pytest.mark.parametrize("entry", ENTRIES, ids=[e["id"] for e in ENTRIES])
def test_cached_session_is_fresh_and_grounded(entry):
    turn = replay(entry)
    assert not any("differ" in n for n in turn.notes), f"{entry['id']} is stale; re-record the demo cache"
    assert turn.unmatched_numbers == [], f"{entry['id']} states numbers no tool produced: {turn.unmatched_numbers}"
