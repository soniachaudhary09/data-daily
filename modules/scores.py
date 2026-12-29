"""Saves and reads every answer. All numbers in the app come from here."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from modules.database import oldest_first, run

# Reading is remembered for a few minutes, so pages open quickly. Saving an answer clears it.
remembered = st.cache_data(ttl=300, max_entries=500, show_spinner=False)


def today():
    return datetime.now(ZoneInfo("Asia/Kolkata")).date()


# ---------- Answers ----------
def save_attempt(name, question_id, topic, correct):
    run("INSERT INTO attempts (name, day, question_id, topic, correct) VALUES (?, ?, ?, ?, ?)",
        (name, str(today()), question_id, topic, int(correct)))
    attempts.clear(name)


@remembered
def attempts(name):
    """Every answer by this person, oldest first."""
    rows = run(f"SELECT day, question_id, topic, correct FROM attempts WHERE name = ? ORDER BY {oldest_first()}", (name,))
    return pd.DataFrame(rows, columns=["day", "question_id", "topic", "correct"])


def status_of(history, question_ids):
    """'Completed' (last answer right), 'Incorrect' (last answer wrong) or 'Not attempted' for each question."""
    last = history.drop_duplicates("question_id", keep="last").set_index("question_id")["correct"]
    names = {1: "Completed", 0: "Incorrect"}
    return pd.Series({i: names.get(last.get(i), "Not attempted") for i in question_ids}, dtype=object)


def streak(history):
    days = set(history["day"])
    day = today()
    if str(day) not in days:
        day -= timedelta(days=1)  # today isn't over yet, so the streak is still alive
    count = 0
    while str(day) in days:
        count += 1
        day -= timedelta(days=1)
    return count


def daily_counts(history, number_of_days):
    """How many questions were answered on each of the last days, including zeros."""
    counts = history["day"].value_counts()
    days = [today() - timedelta(days=n) for n in range(number_of_days - 1, -1, -1)]
    return pd.Series([int(counts.get(str(d), 0)) for d in days], index=days)


# ---------- Games ----------
def save_game(name, game, score, out_of, won):
    run("INSERT INTO game_scores (name, day, game, score, out_of, won) VALUES (?, ?, ?, ?, ?, ?)",
        (name, str(today()), game, score, out_of, int(won)))
    games.clear(name)


@remembered
def games(name):
    rows = run(f"SELECT day, game, score, out_of, won FROM game_scores WHERE name = ? ORDER BY {oldest_first()}", (name,))
    return pd.DataFrame(rows, columns=["day", "game", "score", "out_of", "won"])


# ---------- XP and levels ----------
XP_FOR_LEVEL = {"Easy": 10, "Medium": 20, "Hard": 30}
XP_FOR_WIN = 30
LEVEL_NAMES = [(0, "Beginner"), (250, "Data Explorer"), (800, "Data Enthusiast"), (1800, "Analytics Specialist"), (3200, "Data Analyst Pro")]


def xp(history, played, questions):
    """XP is worked out from saved answers, so it can never be out of step with them.

    Each question gives XP the first time you get it right. Answers you mark yourself
    (interview questions) don't count. Each game gives XP for its first win of the day.
    """
    solved = questions.loc[questions.index.isin(history.loc[history["correct"] == 1, "question_id"])]
    solved = solved[solved["type"] != "speak"]
    wins = played[played["won"] == 1].drop_duplicates(["day", "game"])
        return sum(XP_FOR_LEVEL.get(name, 10) for name in solved["level"]) + XP_FOR_WIN * len(wins)



def level(points):
    """Returns (level number, name, XP where it starts, XP where the next one starts or None)."""
    number = max(i for i, (start, _) in enumerate(LEVEL_NAMES) if points >= start)
    following = LEVEL_NAMES[number + 1][0] if number + 1 < len(LEVEL_NAMES) else None
    return number + 1, LEVEL_NAMES[number][1], LEVEL_NAMES[number][0], following


# ---------- The kind of interview a person chose last ----------
def saved_track(name):
    rows = run("SELECT value FROM settings WHERE key = ?", (f"track:{name}",))
    return rows[0][0] if rows else ""


def save_track(name, track):
    run("INSERT INTO settings VALUES (?, ?) ON CONFLICT (key) DO UPDATE SET value = excluded.value", (f"track:{name}", track))


# ---------- Mock interviews marked by AI ----------
XP_FOR_INTERVIEW = 50
ANSWERS_FOR_XP = 3  # an interview gives XP only with this many marked answers


def save_interview(name, answers, average):
    """Only the number of answers and the average score. Never the voice or the words."""
    run("INSERT INTO mock_interviews (name, day, answers, average) VALUES (?, ?, ?, ?)", (name, str(today()), answers, average))
    interviews.clear(name)


@remembered
def interviews(name):
    rows = run(f"SELECT day, answers, average FROM mock_interviews WHERE name = ? ORDER BY {oldest_first()}", (name,))
    return pd.DataFrame(rows, columns=["day", "answers", "average"])


def total_xp(history, played, talks, questions):
    days = talks.loc[talks["answers"] >= ANSWERS_FOR_XP, "day"].nunique()
    return xp(history, played, questions) + XP_FOR_INTERVIEW * days


def my_xp(name, questions):
    """All XP: questions, games and AI-marked interviews (one interview a day)."""
    return total_xp(attempts(name), games(name), interviews(name), questions)


def forget_cache(name):
    for table in (attempts, games, interviews):
        table.clear(name)
    leaderboard_data.clear()


# ---------- Leaderboard ----------
@st.cache_data(ttl=60, show_spinner=False)
def leaderboard_data():
    """Only people who chose to be shown."""
    shown = "name IN (SELECT name FROM people WHERE hidden = 0)"
    return (
        [row[0] for row in run("SELECT name FROM people WHERE hidden = 0")],
        pd.DataFrame(run(f"SELECT DISTINCT name, question_id, correct FROM attempts WHERE correct = 1 AND {shown}"),
                     columns=["name", "question_id", "correct"]),
        pd.DataFrame(run(f"SELECT DISTINCT name, day, game, won FROM game_scores WHERE won = 1 AND {shown}"),
                     columns=["name", "day", "game", "won"]),
        pd.DataFrame(run(f"SELECT name, day, answers FROM mock_interviews WHERE {shown}"), columns=["name", "day", "answers"]),
    )


def leaderboard(questions):
    names, solved, wins, talks = leaderboard_data()
    rows = []
    for name in names:
        mine = [t[t["name"] == name] for t in (solved, wins, talks)]
        rows.append({"Name": name, "XP": total_xp(*mine, questions), "Questions solved": int(mine[0]["question_id"].isin(questions.index).sum()),
                     "Games won": len(mine[1])})
    table = pd.DataFrame(rows, columns=["Name", "XP", "Questions solved", "Games won"]).sort_values(["XP", "Name"], ascending=[False, True])
    table.insert(0, "Rank", table["XP"].rank(method="min", ascending=False).astype(int))
    return table.reset_index(drop=True)
