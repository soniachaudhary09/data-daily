import streamlit as st

from modules import quiz, scores, ui
from modules.questions import CCNA_NOTE, LEVELS, SUBJECTS, load_questions, started

questions = load_questions()
st.title("Practice Zone")

if quiz.running("practice"):
    quiz.play("practice", questions)
    st.stop()

st.write("Choose what you want to practise. Leave a box empty to include everything.")
history = scores.attempts(st.session_state.person)
pool = questions[questions["topic"] != "Interview"]

if "wanted_tool" in st.session_state:  # came from a dashboard card
    st.session_state["filter-tools"] = [st.session_state.pop("wanted_tool")]
elif "filter-tools" not in st.session_state:  # begin with the subjects you already practise
    st.session_state["filter-tools"] = started(history, questions)

with st.container(key="card-filters", border=True):
    a, b = st.columns(2)
    tools = SUBJECTS + [t for t in pool["topic"].unique() if t not in SUBJECTS]
    chosen = a.multiselect("Subject", tools, key="filter-tools", placeholder="All subjects")
    if chosen:
        pool = pool[pool["topic"].isin(chosen)]
    skills = b.multiselect("Topic", sorted(pool["skill"].unique()), placeholder="All topics")
    if skills:
        pool = pool[pool["skill"].isin(skills)]
    levels = a.multiselect("Level", LEVELS, placeholder="All levels")
    if levels:
        pool = pool[pool["level"].isin(levels)]
    show = b.selectbox("Show", ["All questions", "Not attempted", "Incorrect", "Completed"])
    if show != "All questions":
        pool = pool[scores.status_of(history, pool.index) == show]
    if (pool["type"] == "write").any() and st.toggle("Only questions where I write SQL"):
        pool = pool[pool["type"] == "write"]
    amount = a.selectbox("How many questions?", [5, 10, 20, 30, "All"], index=1)
    how_many = len(pool) if amount == "All" else min(amount, len(pool))
    if how_many:
        st.caption(f"{len(pool)} questions match. You can stop at any time.")
    else:
        st.caption("No questions match. Remove a filter to see more.")
    if st.button(f"Start {how_many} question{'' if how_many == 1 else 's'}", type="primary", disabled=not how_many):
        quiz.start("practice", quiz.pick(pool, history, how_many))
        st.rerun()

if "Networking" in chosen:
    ui.note(CCNA_NOTE, ui.SKY, "About the CCNA exam")
