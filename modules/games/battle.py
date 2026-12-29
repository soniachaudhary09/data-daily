"""Data Quiz Battle: 10 questions, 30 seconds each, getting harder."""
import random
import time

import streamlit as st

from modules import ui
from modules.games import leave_button, show_result
from modules.questions import DATA_SUBJECTS, SUBJECTS

TITLE = "Data Quiz Battle"
SECONDS = 30
ROUND = {"Easy": 4, "Medium": 3, "Hard": 3}
POINTS = {"Easy": 10, "Medium": 20, "Hard": 30}
NEEDED = 6  # correct answers to win


MIX = "Data Analyst mix"


def choose(g, questions):
    with st.container(key="card-question", border=True):
        subject = st.radio("What do you want to be asked about?", [MIX, *SUBJECTS], key="battle-subject",
                           captions=["SQL, Excel, Power BI and Python together"] + [""] * len(SUBJECTS))
        st.write("The clock starts as soon as you press the button.")
        if st.button("Start the battle", key="battle-start", type="primary"):
            start(g, questions, DATA_SUBJECTS if subject == MIX else [subject])
            st.rerun()
    leave_button()


def start(g, questions, subjects):
    pool = questions[(questions["type"] == "choice") & questions["topic"].isin(subjects)]
    ids = []
    for level, count in ROUND.items():
        ids += random.sample(list(pool.index[pool["level"] == level]), count)
    g.update(ids=ids, number=0, points=0, right=0, answer=None, began=time.time(), seed=random.random())


def time_left(g):
    return SECONDS - (time.time() - g["began"])


@st.fragment(run_every=1)
def clock(g):
    left = time_left(g)
    if left <= 0:
        st.rerun()  # reload the whole page, which marks the question as timed out
    ui.html(f'<div class="dd-clock">⏱️ {int(left) + 1} seconds</div>'
            + ui.bar(left / SECONDS, ui.TEAL if left > 10 else ui.CORAL).replace("dd-bar", "dd-bar dd-gap", 1))


def play(g, questions):
    if "ids" not in g:
        choose(g, questions)
        return
    total = len(g["ids"])
    if g["number"] >= total:
        most = sum(POINTS[level] * n for level, n in ROUND.items())
        show_result(g, TITLE, g["points"], most, g["right"] >= NEEDED, f"You got {g['right']} of {total} questions right.")
        return

    q = questions.loc[g["ids"][g["number"]]]
    if g["answer"] is None and time_left(g) <= 0:
        g["answer"] = ""  # out of time

    st.markdown(f"**Question {g['number'] + 1} of {total}** · {g['points']} points")
    if g["answer"] is None:
        clock(g)
    with st.container(key="card-question", border=True):
        ui.badges(q)
        st.markdown(q["question"])
        if g["answer"] is None:
            options = [q["answer"], q["wrong1"], q["wrong2"], q["wrong3"]]
            random.Random(f"{g['seed']}{g['number']}").shuffle(options)
            for n, option in enumerate(options):
                if st.button(option, key=f"battle-{g['seed']}-{g['number']}-{n}", width="stretch"):
                    in_time = time_left(g) > 0
                    g["answer"] = option if in_time else ""
                    if in_time and option == q["answer"]:
                        g["right"] += 1
                        g["points"] += POINTS[q["level"]]
                    st.rerun()
        else:
            if g["answer"] == q["answer"]:
                ui.note(q["explanation"], ui.TEAL, f"Correct! +{POINTS[q['level']]} points")
            else:
                ui.note(q["explanation"], ui.CORAL, "Not this time" if g["answer"] else "Time's up!")
                st.markdown(f"**Correct answer:** {q['answer']}")
            st.caption("The clock is stopped. It starts again on the next question.")
            if st.button("See my score" if g["number"] + 1 == total else "Next question", key=f"battle-next-{g['number']}", type="primary"):
                g.update(number=g["number"] + 1, answer=None, began=time.time())
                st.rerun()
    leave_button()
