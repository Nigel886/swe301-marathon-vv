"""Minimal shared error types for expected domain conflicts.

Feature routes raise these when a request fails for a *known* reason (a full
category, a duplicate entry, an unknown record or a closed window) and map them
to a safe response. Unexpected programming or database errors are deliberately
not modelled here: they propagate to the registered 500 handler, which logs the
failure and returns a generic page.

User-facing messages must never contain SQL, stack traces, file paths,
credentials or another participant's data.
"""

from __future__ import annotations

import sqlite3

from flask import Flask, render_template


class DomainError(Exception):
    """Base class for an expected conflict that is safe to report to the user."""

    default_message = "The request could not be completed."

    def __init__(self, message: str | None = None) -> None:
        self.message = message or self.default_message
        super().__init__(self.message)


class CapacityExceeded(DomainError):
    """The selected race category or collection slot has no places left."""

    default_message = "No places remain for the selected option."


class DuplicateRecord(DomainError):
    """The participant already holds the record the request would create."""

    default_message = "That record already exists."


class UnknownRecord(DomainError):
    """The requested record does not exist or is not visible to this participant."""

    default_message = "The requested record could not be found."


class WindowClosed(DomainError):
    """The action is outside the approved booking window."""

    default_message = "The booking window is not open."


def retry_on_database_contention(error: sqlite3.OperationalError):
    """Show a safe retry page for SQLite locks on an opted-in blueprint."""
    # Extended SQLite result codes retain the primary code in the low byte.
    primary_code = getattr(error, "sqlite_errorcode", 0) & 0xFF
    if primary_code not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
        raise error
    return render_template("database_busy.html"), 503, {"Retry-After": "1"}


def register_error_handlers(app: Flask) -> None:
    """Register minimal server-rendered 404 and 500 responses."""

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("404.html"), 404

    @app.errorhandler(500)
    def internal_error(error):
        # Log a summary only; the response itself must stay generic.
        app.logger.error("Unhandled server error: %s", type(error).__name__)
        return render_template("500.html"), 500
