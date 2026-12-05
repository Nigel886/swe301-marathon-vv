"""Form validation for race and booking routes."""

from flask import request

from .errors import DomainError


def selection_id(field: str, label: str) -> int:
    """Read one valid SQLite identifier from a form selection."""
    value = request.form.get(field, "")
    if not value.isascii() or not value.isdecimal() or len(value) > 19:
        raise DomainError(f"Choose a valid {label}.")
    identifier = int(value)
    if not 0 < identifier < 2**63:
        raise DomainError(f"Choose a valid {label}.")
    return identifier
