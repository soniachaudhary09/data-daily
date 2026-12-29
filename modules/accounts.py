"""Names and PINs. Each person sees only their own scores.

A 4-digit PIN is light protection, right for practice scores. It is not a place for anything private.
"""
import hashlib
import hmac
import re
import secrets
import time

import streamlit as st

from modules import scores
from modules.database import run, secret

STAY_SIGNED_IN = 30 * 24 * 3600   # 30 days
TRIES = 5                          # wrong PINs before a wait
WAITS = [5 * 60, 30 * 60, 24 * 3600]  # each wait is longer than the one before


class AccountError(Exception):
    """A problem, explained in words the person can act on."""


# ---------- Checking what people type ----------
def clean_name(name):
    name = " ".join(name.split()).title()
    if not 2 <= len(name) <= 20:
        raise AccountError("Your name needs 2 to 20 letters.")
    if not re.fullmatch(r"[\w .'-]+", name) or not re.search(r"[^\W\d_]", name):
        raise AccountError("Use letters, numbers and spaces in your name.")
    return name


def clean_pin(pin):
    pin = pin.strip()
    if not re.fullmatch(r"[0-9]{4}", pin):
        raise AccountError("Your PIN must be 4 numbers.")
    return pin


def new_pin(pin):
    pin = clean_pin(pin)
    if len(set(pin)) == 1 or pin in "0123456789" or pin in "9876543210":
        raise AccountError("That PIN is too easy to guess. Choose another one.")
    return pin


def _key(name):
    return name.casefold()


def _scramble(pin, salt=None):
    salt = salt or secrets.token_bytes(16)
    return salt.hex() + ":" + hashlib.scrypt(pin.encode(), salt=salt, n=2**14, r=8, p=1).hex()


def _matches(pin, saved):
    return hmac.compare_digest(_scramble(pin, bytes.fromhex(saved.split(":")[0])), saved)


# ---------- Slowing down guesses ----------
def _guarded(guard, is_right):
    """Counts a try before checking it, and makes people wait after too many wrong ones."""
    now = int(time.time())
    rows = run("SELECT locked_until FROM guards WHERE key = ?", (guard,))
    if rows and rows[0][0] > now:
        minutes = (rows[0][0] - now + 59) // 60
        raise AccountError(f"Too many wrong tries. Please wait {minutes} minute{'' if minutes == 1 else 's'} and try again.")
    fails = run("INSERT INTO guards VALUES (?, 1, 0) ON CONFLICT (key) DO UPDATE SET fails = guards.fails + 1 RETURNING fails", (guard,))[0][0]
    if is_right():
        run("DELETE FROM guards WHERE key = ?", (guard,))
        return True
    if fails % TRIES == 0:
        wait = WAITS[min(fails // TRIES, len(WAITS)) - 1]
        run("UPDATE guards SET locked_until = ? WHERE key = ?", (now + wait, guard))
    return False


# ---------- Signing in ----------
def sign_up(name, pin, show_on_leaderboard):
    name, pin = clean_name(name), new_pin(pin)
    made = run("INSERT INTO people VALUES (?, ?, ?, ?, ?) ON CONFLICT (name_key) DO NOTHING RETURNING name",
               (_key(name), name, _scramble(pin), int(not show_on_leaderboard), str(scores.today())))
    if not made:
        raise AccountError(f"The name {name} is already taken. If it's you, use Sign in. If not, add a letter, such as {name[:17]} K.")
    return name


def check_pin(name, pin):
    name, pin = clean_name(name), clean_pin(pin)
    rows = run("SELECT name, pin FROM people WHERE name_key = ?", (_key(name),))
    if not rows:
        raise AccountError(f"I don't know the name {name} yet. Check the spelling, or choose I'm new.")
    if not _guarded("pin:" + _key(name), lambda: _matches(pin, rows[0][1])):
        raise AccountError("That PIN isn't right. Please try again.")
    return rows[0][0]


def _hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def make_token(name):
    """A long random code that keeps this phone or laptop signed in. Only its fingerprint is saved."""
    token, now = secrets.token_urlsafe(32), int(time.time())
    run("DELETE FROM sessions WHERE expires < ?", (now,))
    run("INSERT INTO sessions VALUES (?, ?, ?)", (_hash(token), _key(name), now + STAY_SIGNED_IN))
    return token


def person_from_token(token):
    rows = run("SELECT p.name FROM sessions s JOIN people p ON p.name_key = s.name_key WHERE s.token = ? AND s.expires > ?",
               (_hash(token), int(time.time())))
    return rows[0][0] if rows else ""


@st.cache_data(ttl=60, show_spinner=False)
def still_signed_in(token):
    """Checked about once a minute, so a new PIN signs out other open devices too."""
    return bool(person_from_token(token))


def forget_token(token):
    run("DELETE FROM sessions WHERE token = ?", (_hash(token),))
    still_signed_in.clear(token)


# ---------- Changing things ----------
def set_pin(name, pin):
    """Also signs the person out everywhere."""
    run("UPDATE people SET pin = ? WHERE name_key = ?", (_scramble(new_pin(pin)), _key(name)))
    run("DELETE FROM sessions WHERE name_key = ?", (_key(name),))
    run("DELETE FROM guards WHERE key = ?", ("pin:" + _key(name),))


def is_hidden(name):
    rows = run("SELECT hidden FROM people WHERE name_key = ?", (_key(name),))
    return bool(rows and rows[0][0])


def set_hidden(name, hidden):
    run("UPDATE people SET hidden = ? WHERE name_key = ?", (int(hidden), _key(name)))
    scores.leaderboard_data.clear()


def delete_person(name):
    for table in ("attempts", "game_scores", "mock_interviews"):
        run(f"DELETE FROM {table} WHERE name = ?", (name,))
    run("DELETE FROM settings WHERE key = ?", (f"track:{name}",))
    run("DELETE FROM guards WHERE key = ?", ("pin:" + _key(name),))
    run("DELETE FROM sessions WHERE name_key = ?", (_key(name),))
    run("DELETE FROM people WHERE name_key = ?", (_key(name),))
    scores.forget_cache(name)


# ---------- The owner ----------
def has_owner():
    return len(secret("OWNER_PASSWORD")) >= 10


def is_owner(password):
    return _guarded("owner", lambda: hmac.compare_digest(password.encode(), secret("OWNER_PASSWORD").encode()))


def everyone():
    return [row[0] for row in run("SELECT name FROM people ORDER BY name_key")]
