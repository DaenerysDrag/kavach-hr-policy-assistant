"""
config.py - one place to read settings and secrets.

Order of lookup for every setting:
  1. Environment variable (filled from .env locally via python-dotenv)
  2. st.secrets (Streamlit Community Cloud "Secrets" box)
  3. The default given in code
No key is ever hardcoded in this repo.
"""

import os

from dotenv import load_dotenv

load_dotenv()  # reads .env in the project folder if it exists; harmless otherwise


def get_setting(name: str, default=None):
    """Return a setting from env vars, then st.secrets, else default."""
    value = os.environ.get(name)
    if value:
        return value
    try:
        import streamlit as st
        if name in st.secrets:
            return st.secrets[name]
    except Exception:
        # No secrets.toml (normal when running locally or in tests) -> ignore.
        pass
    return default
