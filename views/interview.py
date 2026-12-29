import streamlit as st

from modules import coach, interview, quiz, scores
from modules.questions import INTERVIEWS, load_questions

questions = load_questions()
st.title("Mock Interviews")

if interview.running():
    interview.play(questions)
    st.stop()
if quiz.running("interview"):
    quiz.play("interview", questions)
    st.stop()

pool = questions[questions["type"] == "speak"]
st.write("Answer aloud, like in a real interview. The AI coach tells you what was good, what to add and how to say it more professionally.")
with st.container(key="card-privacy", border=True):
    st.markdown(interview.BEFORE_YOU_START)

with st.container(key="card-filters", border=True):
    kinds = list(INTERVIEWS)
    last = scores.saved_track(st.session_state.person)
    kind = st.radio("Which interview?", kinds, index=kinds.index(last) if last in kinds else 0, horizontal=True)
    if kind != last:
        scores.save_track(st.session_state.person, kind)
    pool = pool[pool["track"] == kind]
    skills = st.multiselect("Type of question", list(pool["skill"].unique()), placeholder="All types")
    if skills:
        pool = pool[pool["skill"].isin(skills)]
    amount = st.selectbox("How many questions?", [3, 5, 10, "All"], index=0)
    how_many = len(pool) if amount == "All" else min(amount, len(pool))
    chosen = lambda: quiz.pick(pool, scores.attempts(st.session_state.person), how_many)  # noqa: E731
    ready = bool(coach.get_key())
    if not ready:
        st.write("To get feedback, first add your free Gemini key.")
        if st.button("Add my Gemini key", type="primary"):
            st.switch_page("views/settings.py")
    with st.container(horizontal=True):
        if ready and st.button("🎙️ Start with the AI coach", type="primary", disabled=not how_many):
            interview.start(chosen())
            st.rerun()
        if st.button("Practise without AI", disabled=not how_many):
            quiz.start("interview", chosen())
            st.rerun()
    st.caption("Without AI, you compare your answer with the key points yourself, and nothing is sent anywhere.")
