"""Things that every game uses."""
import json
from pathlib import Path

import streamlit as st

from modules import scores, ui

DATA = Path(__file__).parent.parent.parent / "data" / "games"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def leave_button():
    if st.button("Leave game", key="leave", type="tertiary"):
        del st.session_state.game
        st.rerun()


def show_result(g, title, score, out_of, won, extra=""):
    """The last screen of every game. Saves the score once."""
    if "saved" not in g:
        before = scores.games(st.session_state.person)
        same = before[before["game"] == title]
        g["saved"] = {"best": int(same["score"].max()) if len(same) else None,
                      "xp": won and same[(same["won"] == 1) & (same["day"] == str(scores.today()))].empty}
        scores.save_game(st.session_state.person, title, score, out_of, won)
        if won:
            st.balloons()
    with st.container(key="card-result", border=True):
        st.markdown(f"## {'You won! 🎉' if won else 'Good try!'}")
        st.markdown(f"**Score: {score} out of {out_of}**")
        ui.html(ui.bar(score / out_of, ui.PURPLE).replace("dd-bar", "dd-bar dd-gap", 1))
        if extra:
            st.write(extra)
        best = g["saved"]["best"]
        if best is not None and score > best:
            st.write(f"⭐ New personal best! Your old best was {best}.")
        if g["saved"]["xp"]:
            st.write(f"⚡ You earned {scores.XP_FOR_WIN} XP.")
        elif won:
            st.write("You already earned today's XP for this game. Win again tomorrow for more.")
        with st.container(horizontal=True):
            if st.button("Play again", key="again", type="primary"):
                st.session_state.game = {"id": g["id"]}
                st.rerun()
            if st.button("Back to Games Zone", key="back"):
                del st.session_state.game
                st.rerun()
