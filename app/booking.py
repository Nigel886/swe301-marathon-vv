"""DEV-05 kit collection slot selection and booking."""

import sqlite3
from zoneinfo import ZoneInfo

from flask import Blueprint, abort, flash, redirect, render_template, url_for

from . import timeutil
from .auth import current_user, login_required
from .db import get_db, immediate_transaction
from .errors import (
    CapacityExceeded, DomainError, DuplicateRecord, UnknownRecord, WindowClosed,
    retry_on_database_contention,
)
from .forms import selection_id
from .race import get_confirmed_entry_for_user, get_event

bp = Blueprint("booking", __name__)
bp.register_error_handler(sqlite3.OperationalError, retry_on_database_contention)


def _own_booking(user_id: int, event_id: int) -> sqlite3.Row | None:
    return get_db().execute(
        """
        SELECT bookings.id, bookings.status, collection_slots.starts_at, collection_slots.ends_at
        FROM bookings JOIN race_entries ON race_entries.id = bookings.race_entry_id
        JOIN collection_slots ON collection_slots.id = bookings.collection_slot_id
        WHERE race_entries.user_id = ? AND bookings.event_id = ?
        """,
        (user_id, event_id),
    ).fetchone()


def reserve_slot_for_entry(entry_id: int, slot_id: int, user_id: int) -> int:
    """Verify eligibility, consume capacity and save the booking atomically."""
    with immediate_transaction() as db:
        entry = db.execute(
            """
            SELECT race_entries.event_id, events.booking_opens_at, events.booking_closes_at
            FROM race_entries JOIN events ON events.id = race_entries.event_id
            WHERE race_entries.id = ? AND race_entries.user_id = ?
              AND race_entries.status = 'Confirmed'
            """,
            (entry_id, user_id),
        ).fetchone()
        if entry is None:
            raise UnknownRecord("A confirmed entry is required for this event.")

        event_id = entry["event_id"]
        now = timeutil.utc_now()
        if not timeutil.is_booking_window_open(entry["booking_opens_at"], entry["booking_closes_at"], now=now):
            raise WindowClosed()
        if _own_booking(user_id, event_id) is not None:
            raise DuplicateRecord("You already have a collection booking for this event.")
        slot = db.execute(
            "SELECT starts_at FROM collection_slots WHERE id = ? AND event_id = ?",
            (slot_id, event_id),
        ).fetchone()
        if slot is None or not timeutil.is_slot_in_future(slot["starts_at"], now=now):
            raise UnknownRecord("Choose a future collection slot that belongs to this event.")

        updated = db.execute(
            """
            UPDATE collection_slots SET remaining_capacity = remaining_capacity - 1
            WHERE id = ? AND event_id = ? AND remaining_capacity > 0
            """,
            (slot_id, event_id),
        )
        if updated.rowcount != 1:
            raise CapacityExceeded("This collection slot is full.")
        booking = db.execute(
            """
            INSERT INTO bookings (race_entry_id, event_id, collection_slot_id, status, created_at)
            VALUES (?, ?, ?, 'Booked', ?)
            """,
            (entry_id, event_id, slot_id, timeutil.format_utc(now)),
        )
        return booking.lastrowid


def _display_times(slot: sqlite3.Row, timezone: ZoneInfo) -> dict:
    return {
        **dict(slot),
        "local_start": timeutil.format_local(slot["starts_at"], tz=timezone),
        "local_end": timeutil.format_local(slot["ends_at"], fmt="%H:%M", tz=timezone),
    }


@bp.get("/races/<int:event_id>/collection-slots")
@login_required
def list_slots(event_id: int):
    event = get_event(event_id)
    if event is None:
        abort(404)
    user_id = current_user()["id"]
    entry = get_confirmed_entry_for_user(user_id, event_id)
    booking = _own_booking(user_id, event_id) if entry is not None else None
    now = timeutil.utc_now()
    window_open = timeutil.is_booking_window_open(
        event["booking_opens_at"], event["booking_closes_at"], now=now
    )
    slots = []
    if entry is not None and booking is None and window_open:
        timezone = ZoneInfo(event["timezone"])
        candidates = get_db().execute(
            "SELECT * FROM collection_slots WHERE event_id = ? ORDER BY starts_at", (event_id,)
        )
        slots = [
            _display_times(slot, timezone)
            for slot in candidates
            if timeutil.is_slot_in_future(slot["starts_at"], now=now)
        ]
    return render_template(
        "booking/slots.html", event=event, slots=slots, entry=entry,
        booking=booking, window_open=window_open,
    )


@bp.post("/races/<int:event_id>/collection-booking")
@login_required
def create_booking(event_id: int):
    if get_event(event_id) is None:
        abort(404)
    user_id = current_user()["id"]
    try:
        entry = get_confirmed_entry_for_user(user_id, event_id)
        if entry is None:
            raise UnknownRecord("A confirmed entry is required for this event.")
        reserve_slot_for_entry(entry["id"], selection_id("slot_id", "collection slot"), user_id)
    except DomainError as error:
        flash(error.message, "error")
        return redirect(url_for(".list_slots", event_id=event_id), code=303)
    flash("Your collection slot is booked.", "success")
    return redirect(url_for(".my_booking", event_id=event_id), code=303)


@bp.get("/my/collection-booking/<int:event_id>")
@login_required
def my_booking(event_id: int):
    event = get_event(event_id)
    if event is None:
        abort(404)
    booking = _own_booking(current_user()["id"], event_id)
    if booking is None:
        abort(404)
    return render_template(
        "booking/confirmation.html", event=event, booking=_display_times(booking, ZoneInfo(event["timezone"])),
    )
