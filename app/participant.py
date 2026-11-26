"""Access checks for race and booking routes."""

from flask import g, redirect, request, session

from .db import get_db
from .errors import DomainError


def require_participant():
    """Consume the DEV-03 session key until its shared guard is available."""
    user_id = session.get("user_id")
    if type(user_id) is not int or not 0 < user_id < 2**63:
        return redirect("/login")
    user = get_db().execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone()
    if user is None:
        return redirect("/login")
    g.participant_id = user["id"]


def selection_id(field: str, label: str) -> int:
    """Read one valid SQLite identifier from a form selection."""
    value = request.form.get(field, "")
    if not value.isascii() or not value.isdecimal() or len(value) > 19:
        raise DomainError(f"Choose a valid {label}.")
    identifier = int(value)
    if not 0 < identifier < 2**63:
        raise DomainError(f"Choose a valid {label}.")
    return identifier
