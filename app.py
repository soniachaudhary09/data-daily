"""Data Daily - Learn. Practise. Play. Grow.

On your laptop, start it with start.py
"""
import streamlit as st

from components.browser_store import browser_store
from modules import accounts, database, session, ui

st.set_page_config(page_title="Data Daily", page_icon="assets/icon.svg", layout="wide")
ui.apply_style()
st.logo("assets/logo.svg", icon_image="assets/icon.svg", size="large")

if database.needs_setup():
    ui.note("Add DATABASE_URL to this app's Secrets on Streamlit Cloud, then restart it. "
            "Without a database, everyone would share the same scores.", ui.CORAL, "One step is missing")
    st.stop()

saved = browser_store(*session.to_write())


def sign_in_page():
    left, middle, right = st.columns([1, 2, 1])
    with middle, st.container(key="card-welcome", border=True):
        st.markdown("## Welcome to Data Daily 👋")
        st.write("Learn. Practise. Play. Grow.")
        way = st.radio("Have you been here before?", ["I'm new", "Sign in"], horizontal=True, key="way")
        new = way == "I'm new"
        with st.form("sign-in" if not new else "sign-up", border=False):
            name = st.text_input("Your name", max_chars=20, autocomplete="nickname")
            pin = st.text_input("Choose a 4-digit PIN" if new else "Your 4-digit PIN", type="password", max_chars=4,
                                autocomplete="new-password" if new else "current-password")
            if new:
                st.caption("Don't use your bank or phone PIN. Write this one down: you need it to get your scores back.")
                show = st.checkbox("Show my name and XP on the leaderboard", value=True)
            if st.form_submit_button("Let's start" if new else "Sign in", type="primary"):
                try:
                    person = accounts.sign_up(name, pin, show) if new else accounts.check_pin(name, pin)
                    session.sign_in(person)
                except accounts.AccountError as problem:
                    st.warning(str(problem))
                else:
                    st.rerun()
        if new:
            st.caption("Anyone using this app can see leaderboard names, so a nickname is fine. You can hide yourself at any time in Settings.")
        else:
            st.caption("Forgot your PIN? Ask the person who shared this app with you to reset it.")


PAGES = [
    st.Page("views/dashboard.py", title="Dashboard", icon=":material/dashboard:", default=True),
    st.Page("views/practice.py", title="Practice Zone", icon=":material/code:"),
    st.Page("views/games.py", title="Games Zone", icon=":material/sports_esports:"),
    st.Page("views/interview.py", title="Mock Interviews", icon=":material/forum:"),
    st.Page("views/progress.py", title="My Progress", icon=":material/monitoring:"),
    st.Page("views/leaderboard.py", title="Leaderboard", icon=":material/leaderboard:"),
    st.Page("views/settings.py", title="Settings", icon=":material/settings:"),
]


def main():
    if "person" not in st.session_state and saved is not None:
        session.come_back(saved)
    elif st.session_state.get("person") and not accounts.still_signed_in(st.session_state.token):
        session.sign_out()
        st.rerun()

    person = st.session_state.get("person")
    # The menu is set up even when it is hidden, so a refresh stays on the same page
    page = st.navigation(PAGES, position="sidebar" if person else "hidden")
    if person is None:  # the browser hasn't answered yet
        st.caption("Opening Data Daily...")
    elif not person:
        sign_in_page()
    else:
        st.sidebar.caption(f"👤 {person}")
        page.run()


try:
    main()
except database.DatabaseDown:
    ui.note("The scores can't be reached right now. Wait a few seconds, then refresh this page.", ui.CORAL, "Please try again")
