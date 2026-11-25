"""Tests for the init-db and seed-db CLI commands."""

from app.db import get_db


def test_cli_commands_are_registered(app):
    assert "init-db" in app.cli.commands
    assert "seed-db" in app.cli.commands


def test_init_db_is_idempotent_and_preserves_existing_data(app):
    runner = app.test_cli_runner()

    first = runner.invoke(args=["init-db"])
    assert first.exit_code == 0

    with app.app_context():
        get_db().execute(
            """
            INSERT INTO events
                (name, event_date, timezone, booking_opens_at,
                 booking_closes_at, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                "Existing Event",
                "2027-03-21",
                "Asia/Kuala_Lumpur",
                "2026-11-14T16:00:00Z",
                "2027-03-18T16:00:00Z",
                "Configured",
            ),
        )

    second = runner.invoke(args=["init-db"])

    assert second.exit_code == 0
    with app.app_context():
        stored = get_db().execute("SELECT COUNT(*) FROM events").fetchone()[0]
    assert stored == 1


def test_seed_db_is_idempotent(app):
    runner = app.test_cli_runner()

    first = runner.invoke(args=["seed-db"])
    second = runner.invoke(args=["seed-db"])

    assert first.exit_code == 0
    assert second.exit_code == 0
    assert "created=3" in first.output
    assert "created=0" in second.output


def test_seed_db_reports_a_conflict_with_a_non_zero_exit(app):
    runner = app.test_cli_runner()
    assert runner.invoke(args=["seed-db"]).exit_code == 0

    with app.app_context():
        get_db().execute(
            "UPDATE race_categories SET capacity = 9, remaining_capacity = 9 "
            "WHERE name = '5 KM'"
        )

    result = runner.invoke(args=["seed-db"])
    combined_output = result.output + (getattr(result, "stderr", "") or "")

    assert result.exit_code != 0
    assert "conflicts" in combined_output


def test_seed_db_warns_about_extra_records_without_deleting_them(app):
    runner = app.test_cli_runner()
    assert runner.invoke(args=["seed-db"]).exit_code == 0

    with app.app_context():
        db = get_db()
        event_id = db.execute("SELECT id FROM events").fetchone()[0]
        db.execute(
            """
            INSERT INTO race_categories
                (event_id, name, capacity, remaining_capacity, status)
            VALUES (?, 'Extra Category', 3, 3, 'Configured')
            """,
            (event_id,),
        )

    result = runner.invoke(args=["seed-db"])

    assert result.exit_code == 0
    assert "Warning" in result.output
    assert "Extra Category" in result.output
    with app.app_context():
        stored = get_db().execute(
            "SELECT COUNT(*) FROM race_categories WHERE name = 'Extra Category'"
        ).fetchone()[0]
    assert stored == 1
