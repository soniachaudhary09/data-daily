from html import escape

import plotly.graph_objects as go
import streamlit as st

from modules import quiz, scores, ui
from modules.questions import SUBJECTS, load_questions, short_text, started

questions = load_questions()
history = scores.attempts(st.session_state.person)
status = scores.status_of(history, questions.index)
completed = status == "Completed"

# ---------- Welcome ----------
ui.html(f'<div class="dd-hero"><b>Hey, {escape(st.session_state.person)}! 👋</b>'
        '<span>Ready to sharpen your skills today?</span>'
        '<small>Every question, every game and every challenge brings you one step closer to the job you want.</small></div>')

# ---------- Numbers ----------
days = scores.streak(history)
ui.stat_cards([
    ("Total questions", len(questions), "Ready to practise", "library_books", ui.INDIGO),
    ("Completed", int(completed.sum()), "Last answer was right", "task_alt", ui.TEAL),
    ("Learning streak", f"{days} day{'' if days == 1 else 's'}", "Practise daily to grow it", "local_fire_department", ui.YELLOW),
    ("Accuracy", f"{history['correct'].mean():.0%}" if len(history) else "–",
     f"From {len(history)} answers" if len(history) else "Answer a question to see it", "target", ui.CORAL),
])

points = scores.my_xp(st.session_state.person, questions)
ui.level_card(points, scores.level(points))

# ---------- Continue ----------
if quiz.in_progress("practice"):
    r = st.session_state.practice
    with st.container(key="card-continue", border=True, horizontal=True, vertical_alignment="center"):
        st.markdown(f"**Continue learning:** you're on question {r['number'] + 1} of {len(r['ids'])}.")
        if st.button("Continue", type="primary"):
            st.switch_page("views/practice.py")

# ---------- Tools ----------
st.subheader("Choose a skill")
for tool, column in zip(SUBJECTS, st.columns(len(SUBJECTS))):
    ids = questions.index[questions["topic"] == tool]
    done = int(completed[ids].sum())
    name = tool.replace(" ", "-")
    with column, st.container(key=f"tool-{name}", border=True):
        ui.html(f'<i class="dd-icon" style="font-style:normal;background:{ui.TOOL_COLOUR[tool]};{"color:#fff" if ui.TOOL_COLOUR[tool] == ui.INDIGO else ""}" '
                f'aria-hidden="true">{ui.TOOL_ICON[tool]}</i><div class="dd-title">{tool}</div>'
                + ui.bar(done / max(len(ids), 1), ui.TOOL_COLOUR[tool])
                + f'<div class="dd-soft">{done} of {len(ids)} completed</div>')
        if st.button("Practise", key=f"start-{name}", width="stretch"):
            st.session_state.pop("practice", None)
            st.session_state.wanted_tool = tool
            st.switch_page("views/practice.py")

with st.container(key="card-games", border=True, horizontal=True, vertical_alignment="center"):
    st.markdown("🎮 **Games Zone:** learn by playing, and earn XP.")
    if st.button("Play a game", key="play-games", type="primary"):
        st.switch_page("views/games.py")

# ---------- This week and suggestions ----------
left, right = st.columns([1.2, 1])
with left, st.container(key="card-week", border=True):
    st.markdown("**This week**")
    week = scores.daily_counts(history, 7)
    if week.sum():
        labels = [f"{d:%a}" for d in week.index]
        ui.style_chart(go.Figure(go.Bar(x=labels, y=week.values, text=[v or "" for v in week.values], textposition="outside",
                                        cliponaxis=False, marker_color=ui.CHART,
                                        hovertemplate="%{x}: %{y} questions<extra></extra>")), 235)
    else:
        st.write("No questions answered in the last 7 days. Your chart starts with your first answer.")

with right, st.container(key="card-suggest", border=True):
    st.markdown("**Recommended for you**")
    tools_only = questions[questions["topic"].isin(started(history, questions) or SUBJECTS)]
    waiting = status[tools_only.index]
    wrong = [i for i in reversed(list(dict.fromkeys(history["question_id"]))) if waiting.get(i) == "Incorrect"]
    order = {"Easy": 0, "Medium": 1, "Hard": 2}
    new = tools_only[waiting == "Not attempted"].assign(o=lambda t: t["level"].map(order)).sort_values("o", kind="stable")
    new = list(new.groupby("topic", sort=False).head(1).index)  # one from each tool
    ids = (wrong + new)[:3]
    if ids:
        ui.html("".join(
            f'<div class="dd-row"><i class="dd-dot" style="background:{ui.TOOL_COLOUR[questions.topic[i]]}"></i><div>{escape(short_text(questions.question[i], 70))}'
            f'<div class="dd-soft">{questions.topic[i]} · {questions.level[i]} · {"Try again" if i in wrong else "New"}</div></div></div>' for i in ids))
        if st.button(f"Practise {'these ' + str(len(ids)) if len(ids) > 1 else 'this'}", key="suggest", type="primary"):
            quiz.start("practice", ids)
            st.switch_page("views/practice.py")
    else:
        st.write("You've completed every question. Amazing! 🎉")

# ---------- Recent ----------
if len(history):
    with st.container(key="card-recent", border=True):
        st.markdown("**Recent activity**")
        recent = history[history["question_id"].isin(questions.index)].iloc[::-1].head(5)
        ui.html("".join(
            f'<div class="dd-row"><i class="dd-dot" style="background:{ui.TEAL if row.correct else ui.CORAL}"></i><div>{escape(short_text(questions.question[row.question_id]))}'
            f'<div class="dd-soft">{"Correct" if row.correct else "Not correct"} · {escape(row.topic)} · {row.day}</div></div></div>' for row in recent.itertuples()))
