"""Who is using the app right now, and what their browser should remember."""
import streamlit as st

from modules import accounts, coach
from modules.database import online


def to_write():
    """The last thing the browser was asked to remember, with a number so it is done only once."""
    return st.session_state.get("browser_write", ({}, 0))


def remember_in_browser(**values):
    waiting, number = to_write()
    st.session_state.browser_write = ({**waiting, **values}, number + 1)


def sign_in(name):
    token = accounts.make_token(name)
    st.session_state.person = name
    st.session_state.token = token
    remember_in_browser(token=token)


def come_back(saved):
    """Sign in again after a refresh, using what this browser remembers."""
    st.session_state.person = accounts.person_from_token(saved["token"]) if saved.get("token") else ""
    if st.session_state.person:
        st.session_state.token = saved["token"]
        if online() and saved.get("gemini"):
            coach.save_key(saved["gemini"])


def sign_out():
    if st.session_state.get("token"):
        accounts.forget_token(st.session_state.token)
    waiting = to_write()
    st.session_state.clear()
    st.session_state.browser_write = waiting
    st.session_state.person = ""
    remember_in_browser(token=None, gemini=None)
