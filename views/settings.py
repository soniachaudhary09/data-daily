import streamlit as st

from modules import accounts, coach, session, ui
from modules.database import online

me = st.session_state.person

st.title("Settings")

with st.container(key="card-key", border=True):
    st.markdown("**Gemini key for the interview coach**")
    if "key_message" in st.session_state:
        ui.note(*st.session_state.pop("key_message"))
    if coach.get_key():
        st.write("✅ Your key is ready to use.")
        with st.container(horizontal=True):
            if st.button("Test my key", type="primary"):
                try:
                    with st.spinner("Asking Google..."):
                        coach.test_key()
                    st.session_state.key_message = ("Your key works. You can start a mock interview.", ui.TEAL)
                except coach.CoachError as problem:
                    st.session_state.key_message = (str(problem), ui.CORAL)
                st.rerun()
            if st.button("Remove my key"):
                coach.remove_key()
                session.remember_in_browser(gemini=None)
                st.rerun()
    else:
        st.write("Paste your key here. You can find it or make a free one at aistudio.google.com. "
                 + ("Everyone uses their own key. It is never saved in the app's database." if online() else
                    "It is saved only on this laptop, in the private folder. Never share it or put it on GitHub."))
        with st.form("key", border=False, clear_on_submit=True):
            key = st.text_input("Gemini key", type="password", autocomplete="off")
            keep = online() and st.checkbox("Remember it on this phone or computer", help="Leave this off if other people use this device.")
            if st.form_submit_button("Save key", type="primary") and key.strip():
                coach.save_key(key)
                if keep:
                    session.remember_in_browser(gemini=key.strip())
                st.rerun()

with st.container(key="card-look", border=True):
    st.markdown("**Light or dark mode**")
    st.write("Open the ⋮ menu at the top right of the page and choose Light, Dark or System.")

with st.container(key="card-person", border=True):
    st.markdown(f"**Your account: {me}**")
    if "account_message" in st.session_state:
        ui.note(st.session_state.pop("account_message"), ui.TEAL)
    shown = not accounts.is_hidden(me)
    if st.toggle("Show my name and XP on the leaderboard", value=shown) != shown:
        accounts.set_hidden(me, shown)
        st.rerun()

    with st.expander("Change my PIN"):
        with st.form("change-pin", border=False, clear_on_submit=True):
            old = st.text_input("Your PIN now", type="password", max_chars=4, autocomplete="current-password")
            new = st.text_input("Your new 4-digit PIN", type="password", max_chars=4, autocomplete="new-password")
            if st.form_submit_button("Change PIN", type="primary"):
                try:
                    accounts.check_pin(me, old)
                    accounts.set_pin(me, new)
                    session.sign_in(me)
                except accounts.AccountError as problem:
                    st.warning(str(problem))
                else:
                    st.session_state.account_message = "Your PIN is changed. Your other devices are signed out."
                    st.rerun()

    with st.expander("Delete my account"):
        st.write("This deletes your name and all your scores for ever. It can't be undone.")
        with st.form("delete-me", border=False, clear_on_submit=True):
            pin = st.text_input("Type your PIN to delete everything", type="password", max_chars=4, autocomplete="current-password")
            if st.form_submit_button("Delete my account"):
                try:
                    accounts.check_pin(me, pin)
                except accounts.AccountError as problem:
                    st.warning(str(problem))
                else:
                    accounts.delete_person(me)
                    session.sign_out()
                    st.rerun()

    if st.button("Sign out"):
        session.sign_out()
        st.rerun()

if accounts.has_owner():
    with st.expander("For the owner of this app"):
        if not st.session_state.get("is_owner"):
            with st.form("owner", border=False, clear_on_submit=True):
                password = st.text_input("Owner password", type="password", autocomplete="off")
                if st.form_submit_button("Open"):
                    try:
                        if accounts.is_owner(password):
                            st.session_state.is_owner = True
                            st.rerun()
                        st.warning("That password isn't right.")
                    except accounts.AccountError as problem:
                        st.warning(str(problem))
        else:
            if "owner_message" in st.session_state:
                ui.note(st.session_state.pop("owner_message"), ui.TEAL)
            people = accounts.everyone()
            st.write(f"{len(people)} people use this app.")
            with st.form("owner-tools", border=False, clear_on_submit=True):
                person = st.selectbox("Person", people)
                action = st.radio("What do you want to do?", ["Give a new PIN", "Delete this person and their scores"])
                fresh = st.text_input("New 4-digit PIN (only for a new PIN)", max_chars=4, autocomplete="off")
                if st.form_submit_button("Do it", type="primary"):
                    try:
                        if action == "Give a new PIN":
                            accounts.set_pin(person, fresh)
                            st.session_state.owner_message = f"{person} has a new PIN. Send it to them, and ask them to change it in Settings."
                        else:
                            accounts.delete_person(person)
                            st.session_state.owner_message = f"{person} and their scores are deleted."
                    except accounts.AccountError as problem:
                        st.warning(str(problem))
                    else:
                        if person == me:
                            session.sign_out()
                        st.rerun()
