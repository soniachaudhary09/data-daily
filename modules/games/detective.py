"""SQL Detective: solve a mystery by writing queries."""
import re
import sqlite3

import streamlit as st

from components.code_editor import code_editor
from modules import ui
from modules.games import leave_button, load, show_result
from modules.quiz import tidy_sql
from modules.sql_runner import run_sql, same_result

TITLE = "SQL Detective"
CLUE_POINTS = 3
CASE_POINTS = 2  # for naming the right answer at the end


def reset_clue(g):
    g.update(code="", output=None, message="", wrong=0, hint=False, solved=False, revealed=False, version=0)


def play(g, _):
    cases = load("cases.json")
    if "case" not in g:
        choose_case(g, cases)
        return
    case = next(c for c in cases if c["id"] == g["case"])
    if g["clue"] < len(case["clues"]):
        investigate(g, case)
    elif "accused" not in g:
        accuse(g, case)
    else:
        right = g["accused"] == case["culprit"]
        with st.container(key="card-ending", border=True):
            st.markdown(f"### {'Case solved! 🕵️' if right else 'The real answer: ' + case['culprit']}")
            st.write(case["ending"])
        most = len(case["clues"]) * CLUE_POINTS + CASE_POINTS
        show_result(g, TITLE, g["score"], most, right and g["score"] >= most * .6)


def choose_case(g, cases):
    st.write("Choose a case.")
    for case, column in zip(cases, st.columns(len(cases))):
        with column, st.container(key=f"card-case-{case['id']}", border=True):
            ui.html(f'<span class="dd-badge" style="background:{ui.LEVEL_COLOUR[case["level"]]}">{case["level"]}</span>'
                    f'<span class="dd-badge dd-plain">{len(case["clues"])} clues</span>')
            st.markdown(f"#### {case['title']}")
            st.write(case["intro"])
            if st.button("Open this case", key=f"open-{case['id']}", type="primary"):
                g.update(case=case["id"], clue=0, score=0, notes=[])
                reset_clue(g)
                st.rerun()
    leave_button()


def notebook(g):
    if g["notes"]:
        with st.expander("My notebook", icon=":material/menu_book:", expanded=False):
            for number, text in enumerate(g["notes"], 1):
                st.markdown(f"{number}. {text}")


def investigate(g, case):
    clue = case["clues"][g["clue"]]
    key = f"case-{case['id']}-{g['clue']}"
    st.markdown(f"**{case['title']}** · Clue {g['clue'] + 1} of {len(case['clues'])} · {g['score']} points")
    left, right = st.columns([1, 1.25], gap="medium")
    with left, st.container(key="card-question", border=True):
        if g["clue"] == 0:
            with st.expander("The story", expanded=True, icon=":material/auto_stories:"):
                st.write(case["intro"])
        notebook(g)
        st.markdown(f"#### 🔎 {clue['title']}")
        st.markdown(clue["task"])
        for table in case["tables"]:
            used = re.search(rf"\b{table}\b", clue["answer"]) is not None
            with st.expander(table, expanded=used and g["clue"] == 0, icon=":material/table:"):
                ui.show_table(run_sql(f"SELECT * FROM {table}", case["setup"]))

    with right, st.container(key="card-editor", border=True):
        g["code"] = code_editor(g["code"], "sql", readonly=g["solved"], height=230, key=f"{key}-code-{g['version']}")
        if not g["solved"]:
            with st.container(horizontal=True):
                run = st.button("Run query", key=f"{key}-run", icon=":material/play_arrow:")
                submit = st.button("Submit clue", key=f"{key}-submit", type="primary")
                if st.button("Hint (−1 point)", key=f"{key}-hint", disabled=g["hint"]):
                    g["hint"] = True
                    st.rerun()
                if st.button("Reset", key=f"{key}-reset", type="tertiary"):
                    g.update(code="", output=None, message="", version=g["version"] + 1)
                    st.rerun()
            if run or submit:
                check(g, case, clue, submit)
            if g["wrong"] >= 2 and st.button("Show me the answer (0 points)", key=f"{key}-reveal", type="tertiary"):
                g.update(solved=True, revealed=True, message="", output=run_sql(clue["answer"], case["setup"]))
                g["notes"].append(clue["found"])
                st.rerun()
        if g["hint"] and not g["solved"]:
            ui.note(clue["hint"], ui.YELLOW, "Hint")
        if g["message"]:
            ui.note(g["message"], ui.CORAL)
        if g["output"] is not None:
            st.markdown("**The result**" if g["revealed"] else "**Your output**")
            ui.show_table(g["output"])
        if g["solved"]:
            ui.note(clue["found"], ui.TEAL, "What this tells us" if g["revealed"] else f"Clue found! +{g['earned']} points")
            with st.expander("One correct way", expanded=g["revealed"]):
                st.code(tidy_sql(clue["answer"]), language="sql", wrap_lines=True)
            last = g["clue"] + 1 == len(case["clues"])
            if st.button("Name the answer" if last else "Next clue", key=f"{key}-next", type="primary"):
                g["clue"] += 1
                reset_clue(g)
                st.rerun()
    leave_button()


def check(g, case, clue, submit):
    g.update(output=None, message="")
    if not g["code"].strip():
        g["message"] = "Write your query first."
        return
    try:
        g["output"] = run_sql(g["code"], case["setup"])
    except (sqlite3.Error, sqlite3.Warning) as error:
        g["message"] = f"SQL says: {str(error).rstrip('.')}. Fix it and try again. You don't lose a point for this."
        return
    if not submit:
        return
    if same_result(g["output"], run_sql(clue["answer"], case["setup"]), order_matters=False):
        g["earned"] = max(1, CLUE_POINTS - g["hint"] - min(g["wrong"], 1))
        g["score"] += g["earned"]
        g["solved"] = True
        g["notes"].append(clue["found"])
        st.rerun()
    g["wrong"] += 1
    g["message"] = "That's not the clue yet. Check the columns, their order and your filters."
    st.rerun()


def accuse(g, case):
    with st.container(key="card-question", border=True):
        st.markdown(f"### {case['question']}")
        with st.expander("My notebook", expanded=True, icon=":material/menu_book:"):
            for number, text in enumerate(g["notes"], 1):
                st.markdown(f"{number}. {text}")
        choice = st.radio("Your answer", case["suspects"], index=None, key=f"accuse-{case['id']}")
        if st.button("Close the case", key="accuse", type="primary"):
            if choice is None:
                st.warning("Choose an answer first.")
            else:
                g["accused"] = choice
                g["score"] += CASE_POINTS * (choice == case["culprit"])
                st.rerun()
    leave_button()
