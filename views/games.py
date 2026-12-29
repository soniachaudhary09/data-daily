import streamlit as st

from modules import scores, ui
from modules.games import battle, bugs, detective, subnet
from modules.questions import load_questions

GAMES = {
    "detective": (detective, "🕵️", "Money is missing and sales are falling. Write SQL to find the clues, then name the answer.", "Medium to Hard", "15 to 25 minutes"),
    "battle": (battle, "⚡", "Choose a subject. 10 questions, 30 seconds each, and they get harder. Get 6 right to win.", "Easy to Hard", "5 minutes"),
    "bugs": (bugs, "🐞", "Find the broken line in each Python program, then choose the fix. Get 70% to win.", "Easy to Hard", "5 to 10 minutes"),
    "subnet": (subnet, "🧮", "Work out masks, network addresses and hosts. The questions are new every time. Get 7 of 10 to win.", "Easy to Hard", "10 to 15 minutes"),
}

questions = load_questions()

if "game" in st.session_state:
    game = st.session_state.game
    module, icon, *_ = GAMES[game["id"]]
    st.title(f"{icon} {module.TITLE}")
    module.play(game, questions)
    st.stop()

ui.html('<div class="dd-hero dd-games"><b>Learn Skills. Play Games. Earn Rewards.</b>'
        f'<span>Win a game to earn {scores.XP_FOR_WIN} XP. Each game gives XP once a day.</span></div>')
played = scores.games(st.session_state.person)
points = scores.my_xp(st.session_state.person, questions)
ui.level_card(points, scores.level(points))

for (game_id, (module, icon, about, level, minutes)), column in zip(GAMES.items(), st.columns(2) + st.columns(2)):
    mine = played[played["game"] == module.TITLE]
    with column, st.container(key=f"tool-game-{game_id}", border=True):
        st.markdown(f"### {icon} {module.TITLE}")
        ui.html(f'<span class="dd-badge" style="background:{ui.YELLOW}">{level}</span><span class="dd-badge dd-plain">{minutes}</span>')
        st.write(about)
        if len(mine):
            best = mine.loc[mine["score"].idxmax()]
            st.caption(f"Your best: {best['score']} of {best['out_of']} · Played {len(mine)} time{'' if len(mine) == 1 else 's'}")
        else:
            st.caption("Not played yet")
        if st.button("Play now", key=f"play-{game_id}", type="primary", width="stretch"):
            st.session_state.game = {"id": game_id}
            st.rerun()
