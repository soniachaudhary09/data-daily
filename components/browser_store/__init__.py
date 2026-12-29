"""Remembers two small things in the person's own browser: that they are signed in, and their Gemini key if they ask."""
from pathlib import Path

import streamlit.components.v1 as components

_store = components.declare_component("data_daily_browser_store", path=str(Path(__file__).parent))


def browser_store(write, write_id):
    """write = {name: text, or None to delete}. Returns what is saved, or None until the browser answers."""
    return _store(write=write, write_id=write_id, key="browser-store", default=None)
