"""The spoken mock interview."""
import io
import random
import wave
from html import escape

import streamlit as st

from components.read_aloud import read_aloud
from modules import coach, scores, ui
from modules.questions import INTERVIEWS

LONGEST = 4 * 60  # seconds
GOOD_SCORE = 6    # a score from here counts as a correct answer in My Progress

BEFORE_YOU_START = """
**Before you start**
- Your recording goes to **Google Gemini**, which writes the feedback. On the free version, Google may use it to improve its products.
- **Don't say** phone numbers, your salary, clients' names or private company details.
- The app **doesn't save your voice** or your words. It keeps only your scores.
- The AI can make mistakes. Check anything that sounds wrong.
- Never learn a sentence that isn't true for you. Replace the [gaps] with your own details.
"""


def start(ids):
    st.session_state.mock = {"ids": list(ids), "number": 0, "take": 0, "feedback": None, "done": [], "seed": random.random()}


def running():
    return "mock" in st.session_state


def play(questions):
    m = st.session_state.mock
    m["ids"] = [i for i in m["ids"] if i in questions.index]
    if m["number"] >= len(m["ids"]):
        report(m, questions)
        return
    question_id = m["ids"][m["number"]]
    q = questions.loc[question_id]
    key = f"mock-{m['seed']}-{m['number']}"
    ui.html(f'<div class="dd-soft">Question {m["number"] + 1} of {len(m["ids"])}</div>'
            + ui.bar(m["number"] / len(m["ids"]), ui.INDIGO).replace("dd-bar", "dd-bar dd-gap", 1))

    with st.container(key="card-question", border=True):
        ui.badges(q)
        st.markdown(f"#### {q['question']}")
        if m["feedback"] is None:
            read_aloud(q["question"], key=f"{key}-hear")
            answer_box(m, q, question_id, f"{key}-{m['take']}")
        else:
            show_feedback(m["feedback"], q)
            with st.container(horizontal=True):
                last = m["number"] + 1 == len(m["ids"])
                if st.button("See my report" if last else "Next question", key=f"{key}-next", type="primary"):
                    m.update(number=m["number"] + 1, take=0, feedback=None)
                    st.rerun()
                if st.button("Try this question again", key=f"{key}-retry"):
                    m.update(take=m["take"] + 1, feedback=None)
                    st.rerun()
    if st.button("Stop here and see my report", key=f"{key}-stop", type="tertiary"):
        m["number"] = len(m["ids"])
        st.rerun()


def answer_box(m, q, question_id, key):
    st.caption("🔒 Don't say phone numbers, your salary, clients' names or private company details. The app doesn't save your voice.")
    way = st.radio("How do you want to answer?", ["🎙️ Speak", "⌨️ Type"], horizontal=True, key=f"mock-way-{m['seed']}-{m['number']}")
    audio, text = None, ""
    if way == "🎙️ Speak":
        recording = st.audio_input("Press the microphone, speak, then press stop. Aim for 1 to 2 minutes.", sample_rate=16000, key=f"{key}-voice")
        if recording:
            audio = recording.getvalue()
            st.caption("Listen to it above. If you want to change it, record again before you send it.")
    else:
        text = st.text_area("Your answer", key=f"{key}-text", height=170, max_chars=4000)

    if st.button("Get feedback", key=f"{key}-send", type="primary", disabled=not (audio or text.strip())):
        if audio and length(audio) > LONGEST:
            st.warning(f"Your answer is longer than {LONGEST // 60} minutes. Interviewers like short answers, so please record a shorter one.")
            return
        try:
            with st.spinner("Your coach is listening..." if audio else "Your coach is reading..."):
                feedback = coach.give_feedback(q["question"], q["answer"], INTERVIEWS.get(q["track"], INTERVIEWS["Data Analyst"]), text.strip(), audio)
        except coach.CoachError as problem:
            ui.note(str(problem), ui.CORAL)
        else:
            if not feedback["transcript"]:
                ui.note("I couldn't hear an answer. Check your microphone and record again. This doesn't count.", ui.CORAL)
                return
            m["feedback"] = feedback
            m["done"] = [d for d in m["done"] if d["id"] != question_id]  # a second try replaces the first
            m["done"].append({"id": question_id, "skill": q["skill"], **feedback})
            scores.save_attempt(st.session_state.person, question_id, q["topic"], feedback["score"] >= GOOD_SCORE)
            st.rerun()
    with st.expander("Stuck? See the key points"):
        st.markdown("\n".join(f"- {p}" for p in q["answer"].split("; ")))


def length(audio):
    try:
        with wave.open(io.BytesIO(audio)) as sound:
            return sound.getnframes() / sound.getframerate()
    except (wave.Error, EOFError, ZeroDivisionError):
        return 0


def points(title, items, colour):
    if items:
        rows = "".join(f"<li>{escape(i)}</li>" for i in items)
        ui.html(f'<div class="dd-note" style="border-left-color:{colour}"><b>{title}</b><ul style="margin:.3rem 0 0">{rows}</ul></div>')


def show_feedback(f, q):
    colour = ui.TEAL if f["score"] >= GOOD_SCORE else ui.YELLOW if f["score"] >= 4 else ui.CORAL
    ui.html(f'<div class="dd-clock">Score: {f["score"]} out of 10</div>' + ui.bar(f["score"] / 10, colour).replace("dd-bar", "dd-bar dd-gap", 1))
    points("What was good", f["good"], ui.TEAL)
    points("What to add or change", f["add"], ui.CORAL)
    points("Tell the interviewer more about", f["ask"], ui.YELLOW)
    if f["better"]:
        ui.note(f["better"], ui.PURPLE, "A more professional way to say it")
        st.caption("Replace anything in [brackets] with your own true details.")
    with st.expander("What you said"):
        st.text(f["transcript"])
    with st.expander("Key points of a good answer"):
        st.markdown("\n".join(f"- {p}" for p in q["answer"].split("; ")) + f"\n\n**Tip:** {q['explanation']}")


def report(m, questions):
    done = m["done"]
    with st.container(key="card-score", border=True):
        if not done:
            st.markdown("## No answers this time")
        else:
            average = sum(d["score"] for d in done) / len(done)
            if "saved" not in m:
                before = scores.interviews(st.session_state.person)
                first = before[(before["day"] == str(scores.today())) & (before["answers"] >= scores.ANSWERS_FOR_XP)].empty
                m["saved"] = {"xp": first and len(done) >= scores.ANSWERS_FOR_XP}
                scores.save_interview(st.session_state.person, len(done), average)
            st.markdown(f"## Your average: {average:.1f} out of 10")
            ui.html(ui.bar(average / 10, ui.TEAL).replace("dd-bar", "dd-bar dd-gap", 1))
            if m["saved"]["xp"]:
                st.write(f"⚡ You earned {scores.XP_FOR_INTERVIEW} XP.")
            best, worst = max(done, key=lambda d: d["score"]), min(done, key=lambda d: d["score"])
            if best["score"] != worst["score"]:
                ui.note(questions.question[best["id"]], ui.TEAL, f"Your strongest answer: {best['score']} out of 10")
                ui.note(questions.question[worst["id"]], ui.CORAL, f"Practise this one again: {worst['score']} out of 10")
            st.markdown("**All your answers**")
            for d in done:
                with st.expander(f"{d['score']} out of 10 · {questions.question[d['id']]}"):
                    show_better(d)
            st.caption("This feedback isn't saved. Copy anything you want to keep before you leave this page.")
        if st.button("Start another interview", key="mock-again", type="primary"):
            del st.session_state.mock
            st.rerun()


def show_better(d):
    if d["add"]:
        st.markdown("**What to add or change**")
        st.text("\n".join(f"• {a}" for a in d["add"]))
    if d["better"]:
        st.markdown("**A more professional way to say it**")
        st.text(d["better"])
