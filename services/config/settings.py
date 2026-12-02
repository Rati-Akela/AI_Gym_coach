"""Runtime settings read from environment variables or Streamlit secrets (never hard-coded)."""

from __future__ import annotations

import os


def get_secret(name: str, default: str = "") -> str:
    """Environment variable first, then st.secrets; empty string when neither is set."""
    value = os.environ.get(name, "")
    if value:
        return value
    try:
        import streamlit as st

        return str(st.secrets.get(name, default))
    except Exception:  # no secrets.toml, or running outside Streamlit
        return default


def get_rtc_configuration() -> dict:
    """ICE servers for WebRTC.

    STUN alone works on most home networks. Some mobile and corporate networks need a TURN relay:
    set TURN_URL, TURN_USERNAME and TURN_CREDENTIAL (e.g. a free Metered or Twilio account).
    """
    servers = [{"urls": ["stun:stun.l.google.com:19302"]}]
    turn_url = get_secret("TURN_URL")
    if turn_url:
        servers.append(
            {
                "urls": [u.strip() for u in turn_url.split(",")],
                "username": get_secret("TURN_USERNAME"),
                "credential": get_secret("TURN_CREDENTIAL"),
            }
        )
    return {"iceServers": servers}
