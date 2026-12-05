"""DEV-04 race entry and own-entry confirmation."""

import sqlite3

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from .auth import current_user, login_required
from .db import get_db, immediate_transaction
from .errors import (
    CapacityExceeded, DomainError, DuplicateRecord, UnknownRecord, retry_on_database_contention,
)
from .forms import selection_id
from .timeutil import utc_now_iso

bp = Blueprint("race", __name__)
bp.register_error_handler(sqlite3.OperationalError, retry_on_database_contention)


def get_event(event_id: int) -> sqlite3.Row | None:
    if event_id >= 2**63:
        return None
    return get_db().execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()


def get_confirmed_entry_for_user(user_id: int, event_id: int) -> sqlite3.Row | None:
    return get_db().execute(
        """
        SELECT race_entries.*, race_categories.name AS category_name
        FROM race_entries JOIN race_categories ON race_categories.id = race_category_id
        WHERE user_id = ? AND race_entries.event_id = ? AND race_entries.status = 'Confirmed'
        """,
        (user_id, event_id),
    ).fetchone()


def confirm_entry(user_id: int, event_id: int, category_id: int) -> int:
    """Confirm one entry and consume one category place in the same transaction."""
    with immediate_transaction() as db:
        category = db.execute(
            "SELECT id FROM race_categories WHERE id = ? AND event_id = ?",
            (category_id, event_id),
        ).fetchone()
        if category is None:
            raise UnknownRecord("Choose a category that belongs to this event.")
        if get_confirmed_entry_for_user(user_id, event_id) is not None:
            raise DuplicateRecord("You already have an entry for this event.")

        updated = db.execute(
            """
            UPDATE race_categories SET remaining_capacity = remaining_capacity - 1
            WHERE id = ? AND event_id = ? AND remaining_capacity > 0
            """,
            (category_id, event_id),
        )
        if updated.rowcount != 1:
            raise CapacityExceeded("This race category is full.")
        entry = db.execute(
            """
            INSERT INTO race_entries (user_id, event_id, race_category_id, status, created_at)
            VALUES (?, ?, ?, 'Confirmed', ?)
            """,
            (user_id, event_id, category_id, utc_now_iso()),
        )
        return entry.lastrowid


@bp.get("/races")
@login_required
def list_races():
    rows = get_db().execute(
        """
        SELECT events.id AS event_id, events.name AS event_name, events.event_date,
               race_categories.name AS category_name, race_categories.remaining_capacity
        FROM events LEFT JOIN race_categories ON race_categories.event_id = events.id
        ORDER BY events.event_date, events.id, race_categories.id
        """
    ).fetchall()
    return render_template("race/list.html", rows=rows)


@bp.route("/races/<int:event_id>/entry", methods=("GET", "POST"))
@login_required
def entry(event_id: int):
    event = get_event(event_id)
    if event is None:
        abort(404)
    user_id = current_user()["id"]
    if request.method == "POST":
        try:
            confirm_entry(user_id, event_id, selection_id("category_id", "race category"))
        except DomainError as error:
            flash(error.message, "error")
            return redirect(url_for(".entry", event_id=event_id), code=303)
        flash("Your race entry is confirmed.", "success")
        return redirect(url_for(".my_entry", event_id=event_id), code=303)

    categories = get_db().execute(
        "SELECT * FROM race_categories WHERE event_id = ? ORDER BY id", (event_id,)
    ).fetchall()
    existing = get_confirmed_entry_for_user(user_id, event_id)
    return render_template("race/entry.html", event=event, categories=categories, entry=existing)


@bp.get("/my/race-entry/<int:event_id>")
@login_required
def my_entry(event_id: int):
    event = get_event(event_id)
    if event is None:
        abort(404)
    confirmed = get_confirmed_entry_for_user(current_user()["id"], event_id)
    if confirmed is None:
        abort(404)
    return render_template("race/confirmation.html", event=event, entry=confirmed)
