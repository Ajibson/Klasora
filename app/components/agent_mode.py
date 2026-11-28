"""Decide whether the agent runs live (Claude API) or offline (recorded replay)."""

from __future__ import annotations

import hmac
import os

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

MAX_LIVE_CALLS = 15


def setting(key: str, default: str = "") -> str:
    """Read from Streamlit secrets first (Cloud), then environment (.env locally)."""
    try:
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:  # no secrets file present
        pass
    return os.environ.get(key, default)


def live_available() -> bool:
    return bool(setting("ANTHROPIC_API_KEY")) and setting("KLASORA_MODE", "offline") in ("live", "auto")


def resolve_mode() -> str:
    """Return 'live' or 'offline'. Live needs a key, mode != offline, and (if set) the passcode."""
    if not live_available():
        return "offline"
    if st.session_state.get("live_unlocked"):
        return "live" if st.session_state.get("live_calls", 0) < MAX_LIVE_CALLS else "offline"
    passcode = setting("KLASORA_LIVE_PASSCODE")
    if not passcode:
        # Local runs with a key and no passcode configured: allow live.
        st.session_state["live_unlocked"] = True
        return "live"
    with st.sidebar.expander("🔐 Live AI mode"):
        entered = st.text_input("Passcode", type="password")
        if entered and hmac.compare_digest(entered, passcode):
            st.session_state["live_unlocked"] = True
            st.rerun()
        elif entered:
            st.error("Wrong passcode.")
    return "offline"


def export_key_to_env() -> None:
    """The Anthropic client reads ANTHROPIC_API_KEY from the environment."""
    key = setting("ANTHROPIC_API_KEY")
    if key:
        os.environ["ANTHROPIC_API_KEY"] = key
    model = setting("KLASORA_MODEL")
    if model:
        os.environ["KLASORA_MODEL"] = model
