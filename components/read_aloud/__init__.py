"""A button that reads a question aloud with the computer's own voice. Nothing is sent anywhere."""
from pathlib import Path

import streamlit.components.v1 as components

_button = components.declare_component("data_daily_read_aloud", path=str(Path(__file__).parent))


def read_aloud(text, key=None):
    _button(text=text, key=key, default=None)
