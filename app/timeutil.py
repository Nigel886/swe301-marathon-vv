"""UTC storage and ``Asia/Kuala_Lumpur`` display helpers.

Approved time convention (ADR-09): timestamps are validated in Python, stored
as canonical UTC ISO-8601 strings of the form ``YYYY-MM-DDTHH:MM:SSZ``,
compared as UTC instants, and converted to the event's IANA timezone only for
display. ``Asia/Kuala_Lumpur`` is the approved demo timezone.

The only wall-clock dependency is :func:`utc_now`. Every predicate accepts an
explicit ``now`` argument so callers and tests can inject a fixed instant
instead of depending on the system date.
"""

from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

UTC = timezone.utc
CANONICAL_UTC_FORMAT = "%Y-%m-%dT%H:%M:%SZ"

try:
    DISPLAY_TIMEZONE = ZoneInfo("Asia/Kuala_Lumpur")
except ZoneInfoNotFoundError as error:  # pragma: no cover - platform data issue
    raise RuntimeError(
        "The IANA timezone database is unavailable, so Asia/Kuala_Lumpur "
        "cannot be resolved. On Windows this normally means the 'tzdata' "
        "package is missing; install dependencies with "
        "'pip install -r requirements-dev.txt'."
    ) from error


def utc_now() -> datetime:
    """Return the current instant as an aware UTC datetime (whole seconds)."""
    return datetime.now(UTC).replace(microsecond=0)


def utc_now_iso() -> str:
    """Return the current instant in canonical UTC storage format."""
    return format_utc(utc_now())


def parse_utc(value: str) -> datetime:
    """Parse a canonical UTC timestamp into an aware UTC datetime.

    Parsing is semantic, not merely a character-shape check: the value must be
    a real calendar date and time (``2027-02-31T00:00:00Z`` is rejected), must
    use zero-padded fields, and must not carry an offset or fractional seconds.
    """
    if not isinstance(value, str):
        raise TypeError("parse_utc() expects a string timestamp")

    try:
        parsed = datetime.strptime(value, CANONICAL_UTC_FORMAT)
    except ValueError as error:
        raise ValueError(
            f"{value!r} is not a valid UTC timestamp; expected "
            "YYYY-MM-DDTHH:MM:SSZ"
        ) from error

    if parsed.strftime(CANONICAL_UTC_FORMAT) != value:
        raise ValueError(
            f"{value!r} is not canonical; expected zero-padded "
            "YYYY-MM-DDTHH:MM:SSZ"
        )

    return parsed.replace(tzinfo=UTC)


def as_utc(value: datetime) -> datetime:
    """Normalise an aware datetime to UTC, rejecting naive values."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(
            "naive datetime received; use a timezone-aware UTC datetime"
        )
    return value.astimezone(UTC)


def format_utc(value: datetime) -> str:
    """Format an aware datetime as a canonical UTC storage string."""
    return as_utc(value).strftime(CANONICAL_UTC_FORMAT)


def _to_utc(value: str | datetime) -> datetime:
    """Accept either a canonical UTC string or an aware datetime."""
    return parse_utc(value) if isinstance(value, str) else as_utc(value)


def to_local(
    value: str | datetime,
    *,
    tz: ZoneInfo = DISPLAY_TIMEZONE,
) -> datetime:
    """Convert a stored UTC instant to an aware display-timezone datetime."""
    return _to_utc(value).astimezone(tz)


def format_local(
    value: str | datetime,
    *,
    fmt: str = "%Y-%m-%d %H:%M",
    tz: ZoneInfo = DISPLAY_TIMEZONE,
) -> str:
    """Format a stored UTC instant for display in the event timezone."""
    return to_local(value, tz=tz).strftime(fmt)


def is_slot_in_future(
    starts_at: str | datetime,
    *,
    now: datetime | None = None,
) -> bool:
    """Return ``True`` when the slot start is strictly later than ``now``."""
    reference = as_utc(now) if now is not None else utc_now()
    return _to_utc(starts_at) > reference


def is_in_booking_window(
    moment: str | datetime,
    opens_at: str | datetime,
    closes_at: str | datetime,
) -> bool:
    """Return ``True`` when ``opens_at <= moment < closes_at``.

    The closing instant is exclusive: the approved local closing minute
    (``2027-03-18 23:59`` Asia/Kuala_Lumpur) is permitted in full, so the
    stored closing boundary is ``2027-03-18T16:00:00Z`` (ADR-11).
    """
    return _to_utc(opens_at) <= _to_utc(moment) < _to_utc(closes_at)


def is_booking_window_open(
    opens_at: str | datetime,
    closes_at: str | datetime,
    *,
    now: datetime | None = None,
) -> bool:
    """Return ``True`` when the current instant is inside the booking window."""
    reference = as_utc(now) if now is not None else utc_now()
    return is_in_booking_window(reference, opens_at, closes_at)
