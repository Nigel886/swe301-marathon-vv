"""Tests for the shared UTC/timezone utilities."""

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from app import timeutil

KUL = ZoneInfo("Asia/Kuala_Lumpur")
OPENS = "2026-11-14T16:00:00Z"
CLOSES = "2027-03-18T16:00:00Z"


def test_utc_now_is_aware_utc_with_whole_seconds():
    now = timeutil.utc_now()

    assert now.utcoffset() == timedelta(0)
    assert now.microsecond == 0


def test_parse_utc_returns_aware_utc():
    parsed = timeutil.parse_utc("2027-03-19T01:00:00Z")

    assert parsed == datetime(2027, 3, 19, 1, 0, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    "value",
    [
        "2027-03-19T01:00:00+08:00",
        "2027-03-19T01:00:00.000Z",
        "2027-03-19 01:00:00Z",
        "2027-03-19T01:00:00",
        "2027-3-19T01:00:00Z",
        "not-a-timestamp",
    ],
)
def test_parse_utc_rejects_non_canonical_values(value):
    with pytest.raises(ValueError):
        timeutil.parse_utc(value)


@pytest.mark.parametrize(
    "value",
    ["2027-02-31T00:00:00Z", "2027-13-01T00:00:00Z", "2027-03-19T25:00:00Z"],
)
def test_parse_utc_rejects_impossible_dates(value):
    with pytest.raises(ValueError):
        timeutil.parse_utc(value)


def test_parse_utc_rejects_non_string_input():
    with pytest.raises(TypeError):
        timeutil.parse_utc(123)


def test_format_utc_produces_the_canonical_shape():
    moment = datetime(2027, 3, 19, 1, 0, tzinfo=timezone.utc)

    assert timeutil.format_utc(moment) == "2027-03-19T01:00:00Z"


def test_format_utc_rejects_naive_datetimes():
    with pytest.raises(ValueError):
        timeutil.format_utc(datetime(2027, 3, 19, 1, 0))


def test_to_local_converts_utc_to_kuala_lumpur():
    local = timeutil.to_local("2027-03-19T01:00:00Z")

    assert local.utcoffset() == timedelta(hours=8)
    assert local.strftime("%Y-%m-%d %H:%M") == "2027-03-19 09:00"


def test_local_midnight_boundary_is_converted_correctly():
    assert timeutil.to_local("2027-03-18T15:59:00Z").strftime("%H:%M") == "23:59"
    assert (
        timeutil.to_local("2027-03-18T16:00:00Z").strftime("%Y-%m-%d %H:%M")
        == "2027-03-19 00:00"
    )


def test_format_local_uses_the_default_display_format():
    assert timeutil.format_local("2027-03-19T01:00:00Z") == "2027-03-19 09:00"


def test_is_slot_in_future_uses_the_injected_now():
    now = datetime(2027, 3, 1, 0, 0, tzinfo=timezone.utc)

    assert timeutil.is_slot_in_future("2027-03-19T01:00:00Z", now=now) is True
    assert timeutil.is_slot_in_future("2027-03-01T00:00:00Z", now=now) is False
    assert timeutil.is_slot_in_future("2027-02-28T23:59:59Z", now=now) is False


def test_is_slot_in_future_rejects_naive_now():
    with pytest.raises(ValueError):
        timeutil.is_slot_in_future(
            "2027-03-19T01:00:00Z", now=datetime(2027, 3, 1)
        )


def test_is_in_booking_window_boundaries():
    assert timeutil.is_in_booking_window("2026-11-14T15:59:59Z", OPENS, CLOSES) is False
    # The opening instant is inclusive.
    assert timeutil.is_in_booking_window(OPENS, OPENS, CLOSES) is True
    # The closing instant is exclusive.
    assert timeutil.is_in_booking_window(CLOSES, OPENS, CLOSES) is False
    assert timeutil.is_in_booking_window("2027-03-18T15:59:59Z", OPENS, CLOSES) is True
    assert timeutil.is_in_booking_window("2027-03-18T16:00:01Z", OPENS, CLOSES) is False


def test_the_entire_local_closing_minute_is_permitted():
    # 23:59:30 Asia/Kuala_Lumpur is inside the window; local midnight is not.
    last_seconds = datetime(2027, 3, 18, 23, 59, 30, tzinfo=KUL)
    local_midnight = datetime(2027, 3, 19, 0, 0, 0, tzinfo=KUL)

    assert timeutil.is_in_booking_window(last_seconds, OPENS, CLOSES) is True
    assert timeutil.is_in_booking_window(local_midnight, OPENS, CLOSES) is False


def test_is_booking_window_open_uses_the_injected_now():
    before = datetime(2026, 11, 14, 15, 0, tzinfo=timezone.utc)
    inside = datetime(2027, 1, 1, 0, 0, tzinfo=timezone.utc)

    assert timeutil.is_booking_window_open(OPENS, CLOSES, now=before) is False
    assert timeutil.is_booking_window_open(OPENS, CLOSES, now=inside) is True
