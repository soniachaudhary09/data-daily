"""Loads the questions.

data/questions.csv    - SQL, Excel, Power BI, Python and interview questions (replaced when there is an update)
data/networking.csv   - Networking questions (replaced when there is an update)
data/my_questions.csv - your own questions, same columns (never replaced)
"""
import re
from pathlib import Path

import pandas as pd
import streamlit as st

DATA = Path(__file__).parent.parent / "data"
COLUMNS = ["id", "topic", "level", "skill", "type", "question", "answer", "wrong1", "wrong2", "wrong3", "explanation", "track"]
LEVELS = ["Easy", "Medium", "Hard"]
SUBJECTS = ["SQL", "Excel", "Power BI", "Python", "Networking"]
DATA_SUBJECTS = SUBJECTS[:4]

# The two kinds of interview. The question's "track" column says which one it belongs to.
INTERVIEWS = {"Data Analyst": "a Data Analyst", "Networking": "a Network Engineer"}
CCNA_NOTE = ("The networking questions follow the topics of the new CCNA exam (200-301 v2.0), which starts on 3 February 2027, "
             "plus basics that interviewers often ask. If your exam is before that date, also study Cisco's v1.1 topic list.")


@st.cache_data(show_spinner=False)
def _read(files_and_times):
    tables = []
    for file, _ in files_and_times:
        try:
            tables.append(pd.read_csv(file, dtype=str, encoding="utf-8-sig", keep_default_na=False))
        except pd.errors.EmptyDataError:
            pass  # an empty my_questions.csv is fine
    table = pd.concat(tables).reindex(columns=COLUMNS).fillna("")
    table["skill"] = table["skill"].replace("", "Other")
    table["track"] = table["track"].replace("", "Data Analyst")
    return table.drop_duplicates("id").set_index("id")


def load_questions():
    files = [f for f in (DATA / n for n in ("questions.csv", "networking.csv", "my_questions.csv")) if f.exists()]
    return _read(tuple((str(f), f.stat().st_mtime) for f in files))  # read again only when a file changes


def started(history, questions):
    """The subjects this person has already answered a question in."""
    seen = set(questions.loc[questions.index.isin(history["question_id"]), "topic"])
    return [s for s in SUBJECTS if s in seen]


def short_text(question, length=80):
    """The question on one line, without formatting marks."""
    text = re.sub(r"```\w*", " ", question)
    text = re.sub(r"\*\*|`", "", text)
    text = " ".join(text.split())
    return text if len(text) <= length else text[: length - 1].rstrip() + "…"
