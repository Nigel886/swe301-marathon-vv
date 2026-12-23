"""DEV-02 registration and DEV-03 authentication using the shared database.

Only this module writes the production session identity. Passwords remain raw
until hashing/verification; identity never comes from a submitted user id.
"""

from __future__ import annotations

from functools import wraps
import re
import secrets
import sqlite3

from email_validator import EmailNotValidError, validate_email
from flask import (
    Blueprint, current_app, flash, g, make_response, redirect, render_template, request,
    session, url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from .db import get_db, immediate_transaction
from .timeutil import utc_now_iso

bp = Blueprint("auth", __name__)
_USERNAME = re.compile(r"[A-Za-z0-9_]{3,30}\Z")
# Equalise the expensive verification step for an unknown account. This is a
# random, unusable dummy hash, not a seeded user or a built-in credential.
_DUMMY_HASH = generate_password_hash(secrets.token_urlsafe(32))


def current_user() -> sqlite3.Row | None:
    """Return a verified, request-cached user without exposing password hashes."""
    if "_auth_user" not in g:
        g._auth_user = None
        user_id = session.get("user_id")
        if type(user_id) is int and 0 < user_id < 2**63:
            g._auth_user = get_db().execute(
                "SELECT id, name, username, email FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
        if g._auth_user is None:
            session.pop("user_id", None)
    return g._auth_user


def current_user_id() -> int | None:
    """Return the persisted session user's id, or None for an invalid identity."""
    user = current_user()
    return user["id"] if user is not None else None


def login_required(view):
    """Redirect anonymous or invalid identities to the agreed login route."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_user() is None:
            return redirect(url_for("auth.login"))
        # Back after logout must recheck the session for participant pages.
        response = make_response(view(*args, **kwargs))
        response.cache_control.no_store = True
        return response
    return wrapped


def login_user(user_id: int) -> None:
    """Replace the old session with a persisted user's minimal identity."""
    if type(user_id) is not int or not 0 < user_id < 2**63:
        raise ValueError("A persisted user id is required.")
    if get_db().execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone() is None:
        raise ValueError("A persisted user id is required.")
    session.clear()
    session["user_id"] = user_id
    g.pop("_auth_user", None)


def logout_user() -> None:
    """Clear the current client's authenticated session and cached identity."""
    session.clear()
    g._auth_user = None


def _normalise_email(value: str) -> str:
    # Syntax only: this educational prototype accepts .test addresses and
    # never makes registration/login depend on DNS or mail delivery.
    return validate_email(
        value.strip().casefold(), check_deliverability=False, test_environment=True,
    ).normalized.casefold()


def _registration_errors(values, password: str, confirmation: str) -> dict[str, str]:
    errors = {}
    if not 1 <= len(values["name"]) <= 100:
        errors["name"] = "Enter a name between 1 and 100 characters."
    if not _USERNAME.fullmatch(values["username"]):
        errors["username"] = "Use 3–30 letters, digits or underscores."
    try:
        values["email"] = _normalise_email(values["email"])
    except EmailNotValidError:
        errors["email"] = "Enter a valid email address."
    if (len(password) < 8 or not any(c.isalpha() for c in password)
            or not any(c.isdigit() for c in password)):
        errors["password"] = "Use at least 8 characters with letters and digits."
    if not confirmation or confirmation != password:
        errors["password_confirmation"] = "The passwords must match."
    return errors


def _duplicate_errors(db, values) -> dict[str, str]:
    errors = {}
    rows = db.execute(
        "SELECT username, email FROM users WHERE username = ? OR email = ?",
        (values["username"], values["email"]),
    ).fetchall()
    for row in rows:
        if row["username"].casefold() == values["username"].casefold():
            errors["username"] = "That username is already registered."
        if row["email"].casefold() == values["email"].casefold():
            errors["email"] = "That email address is already registered."
    return errors


def _signed_in_destination() -> str:
    """Use the existing race endpoint when integrated; otherwise show login state."""
    endpoint = "race.list_races" if "race.list_races" in current_app.view_functions else "auth.login"
    return url_for(endpoint)


@bp.before_app_request
def reset_cached_identity():
    # An explicitly pushed app context (tests or embedding applications) may
    # span several requests; identity must still be verified on every request.
    g.pop("_auth_user", None)


@bp.app_context_processor
def account_context():
    return {
        "auth_user": current_user(),
        "race_listing_available": "race.list_races" in current_app.view_functions,
    }


@bp.after_request
def prevent_auth_page_caching(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@bp.route("/register", methods=("GET", "POST"))
def register():
    values = {field: request.form.get(field, "").strip() for field in ("name", "username", "email")}
    errors = {}
    if request.method == "POST":
        password = request.form.get("password", "")
        errors = _registration_errors(values, password, request.form.get("password_confirmation", ""))
        if not errors:
            db = get_db()
            password_hash = generate_password_hash(password)
            try:
                with immediate_transaction(db):
                    errors.update(_duplicate_errors(db, values))
                    if not errors:
                        db.execute(
                            """INSERT INTO users
                            (name, username, email, password_hash, status, created_at)
                            VALUES (?, ?, ?, ?, ?, ?)""",
                            (values["name"], values["username"], values["email"],
                             password_hash, "Active", utc_now_iso()),
                        )
            except sqlite3.IntegrityError:
                # A uniqueness race still has to fail safely even when a
                # friendly pre-check did not find the competing record.
                duplicate_errors = _duplicate_errors(db, values)
                if not duplicate_errors:
                    raise
                errors.update(duplicate_errors)
            if not errors:
                logout_user()
                flash("Your account has been created. Please sign in.", "success")
                return redirect(url_for("auth.login"), code=303)
    return render_template("auth/register.html", values=values, errors=errors)


@bp.route("/login", methods=("GET", "POST"))
def login():
    email = request.form.get("email", "").strip()
    errors = {}
    if request.method == "POST":
        password = request.form.get("password", "")
        try:
            email = _normalise_email(email)
        except EmailNotValidError:
            errors["email"] = "Enter a valid email address."
        if not password:
            errors["password"] = "Enter your password."
        if not errors:
            user = get_db().execute(
                "SELECT id, password_hash FROM users WHERE email = ?", (email,),
            ).fetchone()
            try:
                matches = check_password_hash(user["password_hash"] if user else _DUMMY_HASH, password)
            except ValueError:
                matches = False
            if user is not None and matches:
                login_user(user["id"])
                flash("You are now signed in.", "success")
                return redirect(_signed_in_destination(), code=303)
            errors["credentials"] = "Invalid email or password."
    return render_template("auth/login.html", email=email, errors=errors)


@bp.post("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been signed out.", "success")
    return redirect(url_for("auth.login"), code=303)
