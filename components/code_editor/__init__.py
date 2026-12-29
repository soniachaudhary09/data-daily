"""A small dark code editor with line numbers and coloured SQL and Python."""
from pathlib import Path

import streamlit.components.v1 as components

_editor = components.declare_component("data_daily_editor", path=str(Path(__file__).parent))


def code_editor(value="", language="sql", readonly=False, height=220, key=None):
    """Returns the code that is in the editor."""
    result = _editor(value=value, language=language, readonly=readonly, height=height, key=key, default=value)
    return value if result is None else result
