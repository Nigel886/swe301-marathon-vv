"""Tests for the shared Jinja base template."""

from flask import flash, render_template


def _render(app, source: str) -> str:
    with app.test_request_context("/"):
        return app.jinja_env.from_string(source).render()


def test_base_template_provides_title_content_and_scripts_blocks(app):
    html = _render(
        app,
        "{% extends 'base.html' %}"
        "{% block title %}Custom title{% endblock %}"
        "{% block content %}<h1>Custom content</h1>{% endblock %}"
        "{% block scripts %}<script>window.ready = true;</script>{% endblock %}",
    )

    assert "<title>Custom title</title>" in html
    assert "<h1>Custom content</h1>" in html
    assert "window.ready = true;" in html


def test_base_template_has_accessible_structure_and_shared_stylesheet(app):
    html = _render(app, "{% extends 'base.html' %}")

    assert 'lang="en"' in html
    assert 'href="#main-content"' in html
    assert '<main id="main-content"' in html
    assert "css/style.css" in html


def test_flash_messages_are_rendered_with_their_category(app):
    with app.test_request_context("/"):
        flash("Saved successfully.", "success")
        flash("Something failed.", "error")
        html = render_template("404.html")

    assert "Saved successfully." in html
    assert "flash flash-success" in html
    assert "Something failed." in html
    assert "flash flash-error" in html


def test_default_title_is_used_when_a_page_does_not_override_it(app):
    html = _render(app, "{% extends 'base.html' %}")

    assert "Marathon Race Entry and Kit Collection" in html
