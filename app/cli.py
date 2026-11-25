"""Flask CLI commands for shared database setup.

``init-db`` creates the schema idempotently and never drops or overwrites an
existing database. ``seed-db`` inserts or verifies the approved MVP demo
configuration and fails clearly on a configuration conflict.
"""

from __future__ import annotations

import click
from flask import Flask, current_app
from flask.cli import with_appcontext

from .db import init_db
from .seed import SeedConflictError, seed_mvp_data


def init_app(app: Flask) -> None:
    """Register the database CLI commands on the application."""
    app.cli.add_command(init_db_command)
    app.cli.add_command(seed_db_command)


@click.command("init-db")
@with_appcontext
def init_db_command() -> None:
    """Create the shared schema; existing tables and data are preserved."""
    database = current_app.config["DATABASE"]
    init_db()
    click.echo(f"Schema ready at {database} (existing data preserved).")


@click.command("seed-db")
@with_appcontext
def seed_db_command() -> None:
    """Insert or verify the approved MVP demo configuration (idempotent)."""
    try:
        result = seed_mvp_data()
    except SeedConflictError as error:
        raise click.ClickException(str(error)) from error

    click.echo(
        f"Event {result.event_id} ready "
        f"(categories created={result.categories_created}, "
        f"existing={result.categories_existing}; "
        f"slots created={result.slots_created}, "
        f"existing={result.slots_existing})."
    )

    if result.unexpected_categories:
        click.echo(
            "Warning: extra configured race categories were left unchanged: "
            + ", ".join(result.unexpected_categories)
        )
    if result.unexpected_slots:
        click.echo(
            "Warning: extra configured collection slots were left unchanged: "
            + ", ".join(result.unexpected_slots)
        )
