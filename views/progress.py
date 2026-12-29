from html import escape

import plotly.graph_objects as go
import streamlit as st

from modules import scores, ui
from modules.questions import LEVELS, load_questions

ENOUGH_ANSWERS = 3  # don't call a topic weak after only one or two answers

questions = load_questions()
history = scores.attempts(st.session_state.person)
history = history[history["question_id"].isin(questions.index)]
st.title("My Progress")

played = scores.games(st.session_state.person)
points = scores.my_xp(st.session_state.person, questions)
ui.level_card(points, scores.level(points))

if history.empty:
    st.write("Your charts will show here after your first practice.")
    if st.button("Start practising", type="primary"):
        st.switch_page("views/practice.py")
    st.stop()

right_answers = int(history["correct"].sum())
ui.stat_cards([
    ("Answers given", len(history), f"{history['question_id'].nunique()} different questions", "edit_note", ui.INDIGO),
    ("Correct", right_answers, "All attempts", "check_circle", ui.TEAL),
    ("Incorrect", len(history) - right_answers, "These come back to you", "replay", ui.CORAL),
    ("Accuracy", f"{history['correct'].mean():.0%}", "Correct out of all answers", "target", ui.YELLOW),
])

history = history.drop(columns="topic").join(questions[["topic", "level", "skill"]], on="question_id")


def accuracy_chart(group, order, colour_of):
    table = history.groupby(group)["correct"].agg(["mean", "size"]).reindex(order).dropna().iloc[::-1]
    chart = go.Figure(go.Bar(
        x=table["mean"] * 100, y=table.index, orientation="h", marker_color=[colour_of.get(i, ui.PURPLE) for i in table.index],
        text=[f"{m:.0%}" for m in table["mean"]], textposition="outside", cliponaxis=False, customdata=table["size"],
        hovertemplate="%{y}: %{x:.0f}% from %{customdata} answers<extra></extra>"))
    chart.update_xaxes(range=[0, 112], tickvals=[0, 50, 100], ticksuffix="%")
    chart.update_yaxes(ticksuffix="  ")
    ui.style_chart(chart, 80 + 46 * len(table))


a, b = st.columns(2)
with a, st.container(key="card-tools", border=True):
    st.markdown("**Accuracy by subject**")
    accuracy_chart("topic", list(questions["topic"].unique()), {k: ui.CHART if v == ui.INDIGO else v for k, v in ui.TOOL_COLOUR.items()})
with b, st.container(key="card-levels", border=True):
    st.markdown("**Accuracy by level**")
    accuracy_chart("level", LEVELS, ui.LEVEL_COLOUR)

with st.container(key="card-month", border=True):
    st.markdown("**Questions answered, last 30 days**")
    month = scores.daily_counts(history, 30)
    if month.sum():
        chart = go.Figure(go.Bar(x=[f"{d:%d %b}" for d in month.index], y=month.values, marker_color=ui.CHART,
                                 hovertemplate="%{x}: %{y} questions<extra></extra>"))
        chart.update_xaxes(nticks=8)
        ui.style_chart(chart, 230)
    else:
        st.write("Nothing in the last 30 days.")

with st.container(key="card-weak", border=True):
    st.markdown("**Weak areas**")
    skills = history.groupby(["topic", "skill"])["correct"].agg(["mean", "size"]).reset_index()
    weak = skills[(skills["size"] >= ENOUGH_ANSWERS) & (skills["mean"] < .7)].sort_values("mean").head(5)
    if len(weak):
        ui.html("".join(
            f'<div class="dd-row"><div style="flex:1">{escape(w.topic)}: {escape(w.skill)}{ui.bar(w.mean, ui.CORAL)}'
            f'<div class="dd-soft">{w.mean:.0%} correct from {w.count_} answers</div></div></div>'
            for w in weak.rename(columns={"size": "count_"}).itertuples()))
    else:
        st.write(f"None yet. A topic shows here when you've given {ENOUGH_ANSWERS} or more answers and fewer than 70% are right.")

if len(played):
    with st.container(key="card-played", border=True):
        st.markdown("**Games**")
        table = played.groupby("game", sort=False).agg(Played=("score", "size"), Won=("won", "sum"), Best=("score", "max")).reset_index()
        ui.show_table(table.rename(columns={"game": "Game", "Best": "Best score"}))

talks = scores.interviews(st.session_state.person)
if len(talks):
    with st.container(key="card-talks", border=True):
        st.markdown("**Mock interviews marked by AI**")
        talks = talks.iloc[::-1].head(10)
        ui.show_table(talks.assign(average=talks["average"].map("{:.1f} out of 10".format)).rename(
            columns={"day": "Day", "answers": "Answers", "average": "Average score"}))
