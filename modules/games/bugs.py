"""Python Bug Hunter: find the broken line, then choose the fix."""
import random

import streamlit as st

from components.code_editor import code_editor
from modules import ui
from modules.games import leave_button, load, show_result

TITLE = "Python Bug Hunter"
EACH_LEVEL = 2  # bugs from each level in one game


def with_line(bug, new_line):
    lines = bug["code"].split("\n")
    lines[bug["line"] - 1] = new_line
    return "\n".join(lines)


def play(g, _):
    if "bugs" not in g:
        every = load("bugs.json")
        g["bugs"] = [b for level in ui.LEVEL_COLOUR for b in random.sample([x for x in every if x["level"] == level], EACH_LEVEL)]
        g.update(number=0, score=0, line=None, fix=None, seed=random.random())
    total = len(g["bugs"])
    if g["number"] >= total:
        show_result(g, TITLE, g["score"], total * 2, g["score"] >= total * 2 * .7)
        return

    bug = g["bugs"][g["number"]]
    key = f"bug-{g['seed']}-{g['number']}"
    st.markdown(f"**Bug {g['number'] + 1} of {total}** · {g['score']} points")
    left, right = st.columns([1.1, 1], gap="medium")
    with left, st.container(key="card-editor", border=True):
        ui.html(f'<span class="dd-badge" style="background:{ui.LEVEL_COLOUR[bug["level"]]}">{bug["level"]}</span>')
        st.markdown(f"#### {bug['title']}")
        st.write(bug["goal"])
        lines = bug["code"].count("\n") + 1
        done = g["fix"] is not None
        code_editor(with_line(bug, bug["fix"]) if done else bug["code"], "python", readonly=True,
                    height=90 + 21 * lines, key=f"{key}-code-{done}")
        if done:
            st.caption("This is the fixed code.")

    with right, st.container(key="card-question", border=True):
        if g["line"] is None:
            st.markdown("**1. Which line has the bug?**")
            numbers = [n for n, text in enumerate(bug["code"].split("\n"), 1) if text.strip()]
            line = st.radio("Line", numbers, format_func=lambda n: f"Line {n}", index=None, key=f"{key}-line", label_visibility="collapsed")
            if st.button("Check line", key=f"{key}-checkline", type="primary"):
                if line is None:
                    st.warning("Choose a line first.")
                else:
                    g["line"] = line
                    g["score"] += line == bug["line"]
                    st.rerun()
        else:
            if g["line"] == bug["line"]:
                ui.note(f"The bug is on line {bug['line']}.", ui.TEAL, "You found it! +1 point")
            else:
                ui.note(f"The bug is on line {bug['line']}.", ui.CORAL, "Not that line")
            if not done:
                st.markdown("**2. Which line fixes it?**")
                options = [bug["fix"], *bug["wrong"]]
                random.Random(key).shuffle(options)
                fix = st.radio("Fix", options, format_func=lambda t: f"`{t.strip()}`" + (
                    " (outside the loop)" if bug["title"] == "Home too early" and not t.startswith("        ") else
                    " (inside the loop)" if bug["title"] == "Home too early" else ""),
                    index=None, key=f"{key}-fix", label_visibility="collapsed")
                if st.button("Check fix", key=f"{key}-checkfix", type="primary"):
                    if fix is None:
                        st.warning("Choose a fix first.")
                    else:
                        g["fix"] = fix
                        g["score"] += fix == bug["fix"]
                        st.rerun()
            else:
                if g["fix"] == bug["fix"]:
                    ui.note(bug["why"], ui.TEAL, "Fixed! +1 point")
                else:
                    ui.note(bug["why"], ui.CORAL, "That doesn't fix it")
                    st.markdown(f"**Correct fix:** `{bug['fix'].strip()}`")
                if st.button("See my score" if g["number"] + 1 == total else "Next bug", key=f"{key}-next", type="primary"):
                    g.update(number=g["number"] + 1, line=None, fix=None)
                    st.rerun()
    leave_button()
