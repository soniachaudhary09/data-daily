"""Runs a round of questions. Used by the Practice Zone and Mock Interviews."""
import random
import re
import sqlite3

import pandas as pd
import streamlit as st

from components.code_editor import code_editor
from modules import scores, ui
from modules.sql_runner import check_sql, run_sql, tables_needed

OLD_MISTAKES = 0.3  # up to 30% of each round is questions you got wrong before


def pick(pool, history, how_many):
    """Some old mistakes, then new questions, then ones you already know."""
    status = scores.status_of(history, pool.index)
    ids = list(pool.index)
    random.shuffle(ids)
    wrong = [i for i in ids if status[i] == "Incorrect"]
    new = [i for i in ids if status[i] == "Not attempted"]
    right = [i for i in ids if status[i] == "Completed"]
    few = max(1, round(how_many * OLD_MISTAKES))
    chosen = (wrong[:few] + new + wrong[few:] + right)[:how_many]
    random.shuffle(chosen)
    return chosen


def start(place, ids):
    """place is 'practice' or 'interview', so each page keeps its own round."""
    st.session_state[place] = {"ids": list(ids), "number": 0, "results": [], "round": random.random()}
    clear_answer(st.session_state[place])


def clear_answer(r):
    r.update(checked=None, note="", revealed=False, code="", output=None, error="", version=0)


def running(place):
    return place in st.session_state


def in_progress(place):
    r = st.session_state.get(place)
    return bool(r) and r["number"] < len(r["ids"])


def save(r, question_id, topic, correct, note=""):
    r["checked"], r["note"] = bool(correct), note
    r["results"].append((topic, bool(correct)))
    scores.save_attempt(st.session_state.person, question_id, topic, correct)
    st.rerun()


def play(place, questions):
    r = st.session_state[place]
    r["ids"] = [i for i in r["ids"] if i in questions.index]
    if r["number"] >= len(r["ids"]):
        finish(place, r)
        return
    question_id = r["ids"][r["number"]]
    q = questions.loc[question_id]
    # A new name for every question, so an old answer never shows up in the next one
    key = f"{place}-{r['round']}-{r['number']}"

    ui.html(f'<div class="dd-soft">Question {r["number"] + 1} of {len(r["ids"])}</div>'
            + ui.bar(r["number"] / len(r["ids"]), ui.INDIGO).replace("dd-bar", "dd-bar dd-gap", 1))
    if q["type"] == "write":
        ask_sql(r, q, question_id, key)
    elif q["type"] == "speak":
        ask_aloud(r, q, question_id, key)
    else:
        ask_choice(r, q, question_id, key)

    if st.button("Stop here and see my score", key=f"{key}-stop", type="tertiary"):
        r["number"] = len(r["ids"])
        st.rerun()


def next_button(r, key):
    last = r["number"] + 1 == len(r["ids"])
    if st.button("See my score" if last else "Next question", key=f"{key}-next", type="primary"):
        r["number"] += 1
        clear_answer(r)
        st.rerun()


# ---------- Choose the answer ----------
def ask_choice(r, q, question_id, key):
    with st.container(key="card-question", border=True):
        ui.badges(q)
        st.markdown(q["question"])
        options = [q["answer"], q["wrong1"], q["wrong2"], q["wrong3"]]
        random.Random(key).shuffle(options)
        done = r["checked"] is not None
        answer = st.radio("Choose one", options, index=None, key=f"{key}-choice", disabled=done)
        if not done:
            if st.button("Submit answer", key=f"{key}-submit", type="primary"):
                if answer is None:
                    st.warning("Choose an answer first.")
                else:
                    save(r, question_id, q["topic"], answer == q["answer"])
            return
        result(r, q)
        if not r["checked"]:
            st.markdown(f"**Correct answer:** {q['answer']}")
        next_button(r, key)


# ---------- Say it aloud ----------
def ask_aloud(r, q, question_id, key):
    with st.container(key="card-question", border=True):
        ui.badges(q)
        st.markdown(f"#### {q['question']}")
        if not r["revealed"]:
            st.write("🗣️ Say your answer aloud, as if you were in the interview. Then check the key points.")
            if st.button("Show key points", key=f"{key}-show", type="primary"):
                r["revealed"] = True
                st.rerun()
            return
        st.markdown("**A good answer covers:**\n" + "\n".join(f"- {point}" for point in q["answer"].split("; ")))
        ui.note(q["explanation"], ui.PURPLE, "Tip")
        if r["checked"] is None:
            st.write("How did you do?")
            if st.button("I covered most of these", key=f"{key}-yes", type="primary"):
                save(r, question_id, q["topic"], True)
            if st.button("I missed some, ask me again later", key=f"{key}-no"):
                save(r, question_id, q["topic"], False)
        else:
            next_button(r, key)


# ---------- Write SQL ----------
def ask_sql(r, q, question_id, key):
    done = r["checked"] is not None
    left, right = st.columns([1, 1.25], gap="medium")
    with left, st.container(key="card-question", border=True):
        ui.badges(q)
        st.markdown(q["question"])
        st.caption("Write one SELECT query. This app uses SQLite.")
        for table in tables_needed(q["answer"]):
            with st.expander(table, expanded=True, icon=":material/table:"):
                ui.show_table(run_sql(f"SELECT * FROM {table}"))

    with right, st.container(key="card-editor", border=True):
        r["code"] = code_editor(r["code"], "sql", readonly=done, height=240, key=f"{key}-code-{r['version']}")
        if not done:
            with st.container(horizontal=True):
                run = st.button("Run query", key=f"{key}-run", icon=":material/play_arrow:")
                submit = st.button("Submit answer", key=f"{key}-submit", type="primary")
                reset = st.button("Reset", key=f"{key}-reset", type="tertiary")
            if reset:
                r.update(code="", output=None, error="", version=r["version"] + 1)
                st.rerun()
            if run or submit:
                r["output"], r["error"] = None, ""
                if not r["code"].strip():
                    r["error"] = "Write your query first."
                else:
                    try:
                        r["output"] = run_sql(r["code"])
                        verdict = check_sql(r["code"], q["answer"]) if submit else None
                    except (sqlite3.Error, sqlite3.Warning) as error:
                        r["output"] = None
                        r["error"] = f"SQL says: {str(error).rstrip('.')}. Fix it and try again. This doesn't count as wrong."
                    else:
                        if submit:
                            lucky = ("Your result is right for this data, but the same query gives a wrong result "
                                     "when the data changes. ") if verdict == "lucky" else ""
                            save(r, question_id, q["topic"], verdict == "right", lucky)
        if r["error"]:
            ui.note(r["error"], ui.CORAL)
        if r["output"] is not None:
            st.markdown("**Your output**")
            ui.show_table(r["output"])
            if not done:
                st.caption("Run query only shows your output. Press Submit answer when you are ready.")
        if done:
            result(r, q)
            if not r["checked"]:
                st.markdown("**Expected output**")
                ui.show_table(run_sql(q["answer"]))
            st.markdown("**One correct way**")
            st.code(tidy_sql(q["answer"]), language="sql", wrap_lines=True)
            next_button(r, key)


def tidy_sql(query):
    """Start a new line at each main part, but not inside brackets."""
    out, depth = "", 0
    for part in re.split(r"([()]|\s(?=(?:FROM|WHERE|GROUP BY|HAVING|ORDER BY|LIMIT|LEFT JOIN|JOIN|UNION ALL)\b))", query):
        if part == " " and depth == 0:
            out += "\n"
        else:
            depth += (part == "(") - (part == ")")
            out += part
    return out.replace("LEFT\nJOIN", "LEFT JOIN")


def result(r, q):
    if r["checked"]:
        ui.note(q["explanation"], ui.TEAL, "Correct! 🎉")
    else:
        ui.note(r["note"] + q["explanation"], ui.CORAL, "Not this time")


# ---------- Score ----------
def finish(place, r):
    score, total = sum(ok for _, ok in r["results"]), len(r["results"])
    with st.container(key="card-score", border=True):
        st.markdown(f"## You got {score} out of {total}" if total else "## No answers this time")
        if total:
            ui.html(ui.bar(score / total, ui.TEAL))
        if total >= 5 and score == total:
            st.balloons()
        missed = pd.Series([topic for topic, ok in r["results"] if not ok], dtype=object).value_counts()
        if len(missed):
            st.write(f"You missed the most in **{missed.index[0]}**. Those questions will come back in your next rounds.")
        if st.button("Start another round", key=f"{place}-again", type="primary"):
            del st.session_state[place]
            st.rerun()
