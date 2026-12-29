import streamlit as st

from modules import accounts, scores, ui
from modules.questions import load_questions

SHOWN = 50

st.title("Leaderboard")
table = scores.leaderboard(load_questions())
me = st.session_state.person

if accounts.is_hidden(me):
    ui.note("You are hidden, so others can't see you here. You can change this in Settings.", ui.INDIGO)
if table.empty:
    st.write("Nobody is on the leaderboard yet.")
    st.stop()

mine = table[table["Name"] == me]
if len(mine):
    st.write(f"You are number **{mine['Rank'].iloc[0]}** of {len(table)}, with **{mine['XP'].iloc[0]} XP**.")
top = table.head(SHOWN).copy()
top["Level"] = [scores.level(points)[1] for points in top["XP"]]
top["Rank"] = top["Rank"].map(lambda r: {1: "🥇 1", 2: "🥈 2", 3: "🥉 3"}.get(r, str(r)))
top["Name"] = [f"{name} (you)" if name == me else name for name in top["Name"]]
with st.container(key="card-leaders", border=True):
    ui.show_table(top[["Rank", "Name", "XP", "Level", "Questions solved", "Games won"]], tall=True)
st.caption("The leaderboard updates about once a minute. XP comes only from correct answers, games you win and mock interviews.")
