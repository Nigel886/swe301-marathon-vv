"""DEV-02/03 acceptance tests with database isolation and real CSRF tokens."""

from concurrent.futures import ThreadPoolExecutor
import re
from threading import Barrier

from flask import Blueprint, jsonify, session
import pytest
from werkzeug.security import check_password_hash

from app import auth
from app.auth import current_user, current_user_id, login_required
from app.timeutil import parse_utc


@pytest.fixture
def post_form(client, csrf_token):
    def post(path, **fields):
        return client.post(path, data={"csrf_token": csrf_token(), **fields})
    return post


def registration(**changes):
    fields = dict(name="Test Runner", username="runner_01", email="runner@example.test",
                  password="Password123", password_confirmation="Password123")
    fields.update(changes)
    return fields


@pytest.fixture
def protected_view(app):
    @app.route("/_test/identity", methods=("GET", "POST"))
    @login_required
    def identity():
        user = current_user()
        return jsonify(id=current_user_id(), username=user["username"], fields=user.keys())
    return "/_test/identity"


def test_public_forms_have_csrf_labels_and_password_autocomplete(client):
    for path in ("/register", "/login"):
        response = client.get(path)
        assert response.status_code == 200
        assert b'name="csrf_token"' in response.data
        assert b'<label for="email">' in response.data
        assert b'<label for="password">' in response.data
        assert response.headers["Cache-Control"] == "no-store"
    assert b'autocomplete="new-password"' in client.get("/register").data
    assert b'autocomplete="current-password"' in client.get("/login").data


def test_registration_persists_normalised_account_and_verifiable_hash(post_form, db, client):
    response = post_form("/register", **registration(
        name="  Test Runner  ", username=" Runner_01 ", email=" RUNNER@EXAMPLE.TEST ",
    ))
    assert response.status_code == 303 and response.location == "/login"
    user = db.execute("SELECT * FROM users").fetchone()
    assert (user["name"], user["username"], user["email"], user["status"]) == (
        "Test Runner", "Runner_01", "runner@example.test", "Active",
    )
    assert user["password_hash"] != "Password123"
    assert check_password_hash(user["password_hash"], "Password123")
    parse_utc(user["created_at"])
    with client.session_transaction() as state:
        assert "user_id" not in state
        assert "Password123" not in repr(dict(state))
    page = client.get(response.location)
    assert b"Your account has been created" in page.data
    assert user["password_hash"].encode() not in page.data


@pytest.mark.parametrize("field,value", [
    ("name", ""), ("name", "   "), ("name", "x" * 101),
    ("username", ""), ("username", "ab"), ("username", "x" * 31),
    ("username", "bad user"), ("username", "bad-user"), ("username", "中文abc"),
    ("username", "x'; DROP TABLE users;--"),
    ("email", ""), ("email", "missing-at.example.test"), ("email", "a@@example.test"),
    ("email", "a b@example.test"), ("email", "a@example..test"),
    ("password", ""), ("password", "abc1234"), ("password", "abcdefgh"),
    ("password", "12345678"), ("password", "abc!@#$%"),
    ("password_confirmation", ""), ("password_confirmation", "Different123"),
])
def test_invalid_registration_creates_no_account_and_never_echoes_password(post_form, db, field, value):
    fields = registration(**{field: value})
    response = post_form("/register", **fields)
    assert response.status_code == 200
    assert b"Please correct the fields below" in response.data
    assert db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
    assert b'value="Password123"' not in response.data
    assert b'value="Different123"' not in response.data


@pytest.mark.parametrize("email", ["michelle54@gmailcom", "run01@gmailcom"])
def test_registration_rejects_dotless_domain(post_form, db, email):
    response = post_form("/register", **registration(email=email))
    assert response.status_code == 200
    assert b"Enter a valid email address." in response.data
    assert db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0


def test_registration_accepts_mixed_case_username_with_underscore(post_form, db):
    response = post_form("/register", **registration(username="run_7A"))
    assert response.status_code == 303 and response.location == "/login"
    assert db.execute("SELECT username FROM users").fetchone()[0] == "run_7A"


@pytest.mark.parametrize("missing", ["name", "username", "email", "password", "password_confirmation"])
def test_omitted_registration_field_is_rejected(post_form, db, missing):
    fields = registration()
    fields.pop(missing)
    assert post_form("/register", **fields).status_code == 200
    assert db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0


@pytest.mark.parametrize("name,username", [("A", "abc"), ("n" * 100, "a" * 30)])
def test_registration_accepts_name_and_username_length_boundaries(post_form, db, name, username):
    assert post_form("/register", **registration(name=name, username=username)).status_code == 303
    assert db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1


@pytest.mark.parametrize("password", ["Abcdef12", "Abcd12 !", "  Abcd12  ", "字母abcd12"])
def test_password_policy_has_no_extra_special_character_or_ascii_rule(post_form, db, password):
    assert post_form("/register", **registration(password=password, password_confirmation=password)).status_code == 303
    password_hash = db.execute("SELECT password_hash FROM users").fetchone()[0]
    assert check_password_hash(password_hash, password)
    if password.strip() != password:
        assert not check_password_hash(password_hash, password.strip())


@pytest.mark.parametrize("spaced", [" Runner123", "Runner123 ", " Runner123 "],
                         ids=["leading", "trailing", "both"])
@pytest.mark.parametrize("case", ["exact", "added", "removed"])
def test_login_preserves_password_spaces(post_form, client, spaced, case):
    plain = "Runner123"
    registered = plain if case == "added" else spaced
    submitted = plain if case == "removed" else spaced
    fields = registration(password=registered, password_confirmation=registered)
    assert post_form("/register", **fields).status_code == 303

    response = post_form("/login", email=fields["email"], password=submitted)
    with client.session_transaction() as state:
        if case == "exact":
            assert response.status_code == 303
            assert "user_id" in state
        else:
            assert response.status_code == 200
            assert b"Invalid email or password." in response.data
            assert "user_id" not in state


@pytest.mark.parametrize("changes,feedback", [
    ({"username": "RUNNER_01", "email": "other@example.test"}, b"username is already registered"),
    ({"username": "other_runner", "email": " RUNNER@EXAMPLE.TEST "}, b"email address is already registered"),
])
def test_duplicate_username_or_email_is_case_insensitive(post_form, db, changes, feedback):
    assert post_form("/register", **registration()).status_code == 303
    response = post_form("/register", **registration(**changes))
    assert response.status_code == 200 and feedback in response.data
    assert db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1
    assert not db.in_transaction


def test_database_uniqueness_still_protects_a_missed_precheck(post_form, db, user_factory, monkeypatch):
    user_factory(username="runner_01", email="runner@example.test")
    original = auth._duplicate_errors
    calls = 0

    def miss_once(connection, values):
        nonlocal calls
        calls += 1
        return {} if calls == 1 else original(connection, values)

    monkeypatch.setattr(auth, "_duplicate_errors", miss_once)
    response = post_form("/register", **registration())
    assert response.status_code == 200
    assert b"already registered" in response.data
    assert db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1
    assert not db.in_transaction


def test_competing_registrations_create_exactly_one_account(app, db):
    barrier = Barrier(2)

    def submit():
        with app.test_client() as browser:
            token = re.search(rb'name="csrf_token" value="([^"]+)"', browser.get("/register").data)[1].decode()
            barrier.wait(timeout=10)
            return browser.post("/register", data={**registration(), "csrf_token": token}).status_code

    with ThreadPoolExecutor(max_workers=2) as workers:
        statuses = list(workers.map(lambda _: submit(), range(2)))
    assert sorted(statuses) == [200, 303]
    assert db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1


def test_invalid_form_retains_safe_fields_and_escapes_markup(post_form, db):
    response = post_form("/register", **registration(name='<script>alert("x")</script>', password_confirmation="wrong"))
    assert b"&lt;script&gt;" in response.data and b"<script>" not in response.data
    assert b'value="runner_01"' in response.data
    assert b'value="runner@example.test"' in response.data
    assert db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0


def test_login_establishes_only_verified_identity_and_clears_old_state(app, post_form, client, user_factory, protected_view):
    user = user_factory(email="runner@example.test")
    with client.session_transaction() as state:
        state["untrusted_old_value"] = "discard me"
    response = post_form("/login", email=" RUNNER@EXAMPLE.TEST ", password="Password123", user_id="999")
    expected = "/races" if "race.list_races" in app.view_functions else "/login"
    assert response.status_code == 303 and response.location == expected
    with client.session_transaction() as state:
        assert state["user_id"] == user["id"]
        assert "untrusted_old_value" not in state
        assert "password" not in state and "password_hash" not in state
    identity = client.get(protected_view).json
    assert identity["id"] == user["id"]
    assert "password_hash" not in identity["fields"]
    page = client.get("/login")
    assert page.status_code == 200 and b"You are signed in" in page.data
    assert b'action="/logout"' in page.data
    assert b"Password123" not in page.data


def test_login_redirects_to_agreed_race_endpoint_when_registered(app, post_form, client, user_factory):
    race = Blueprint("race", __name__)

    @race.get("/races")
    @login_required
    def list_races():
        return "Race listing"

    if "race" not in app.blueprints:
        app.register_blueprint(race)
    user_factory(email="runner@example.test")
    response = post_form("/login", email="runner@example.test", password="Password123", next="https://example.org/")
    assert response.status_code == 303 and response.location == "/races"
    assert client.get(response.location).status_code == 200


def test_login_falls_back_to_existing_login_page_without_business_module(app, user_factory, monkeypatch):
    from app import create_app

    user_factory(email="runner@example.test")
    monkeypatch.setattr("app._FEATURE_MODULES", ("auth",))
    standalone = create_app({"TESTING": True, "SECRET_KEY": "test-only-secret-key",
                             "DATABASE": app.config["DATABASE"]})
    browser = standalone.test_client()
    page = browser.get("/login")
    token = re.search(rb'name="csrf_token" value="([^"]+)"', page.data)[1].decode()
    response = browser.post("/login", data={"csrf_token": token,
        "email": "runner@example.test", "password": "Password123"})
    assert response.status_code == 303 and response.location == "/login"
    page = browser.get(response.location)
    assert page.status_code == 200 and b"You are signed in" in page.data


def test_unknown_account_and_wrong_password_have_identical_feedback(post_form, client, user_factory):
    user_factory(email="runner@example.test")
    for email, password in [("unknown@example.test", "Password123"), ("runner@example.test", "WrongPass123")]:
        response = post_form("/login", email=email, password=password)
        assert response.status_code == 200
        assert b"Invalid email or password." in response.data
        assert b"WrongPass123" not in response.data
        assert b"password_hash" not in response.data
        with client.session_transaction() as state:
            assert "user_id" not in state


@pytest.mark.parametrize("fields", [
    {}, {"email": "", "password": "Password123"},
    {"email": "invalid", "password": "Password123"},
    {"email": "runner@example.test"}, {"email": "runner@example.test", "password": ""},
    {"email": "' OR 1=1 --", "password": "Password123"},
])
def test_invalid_login_cannot_create_an_authenticated_session(post_form, client, user_factory, fields):
    user_factory(email="runner@example.test")
    assert post_form("/login", **fields).status_code == 200
    with client.session_transaction() as state:
        assert "user_id" not in state


def test_username_is_not_a_login_identifier(post_form, client, user_factory):
    user_factory(username="runner_01")
    assert post_form("/login", email="runner_01", password="Password123").status_code == 200
    with client.session_transaction() as state:
        assert "user_id" not in state


@pytest.mark.parametrize("path", ["/register", "/login", "/logout"])
@pytest.mark.parametrize("token", [None, "invalid-token"])
def test_auth_posts_require_valid_csrf(client, db, path, token):
    fields = registration()
    if token is not None:
        fields["csrf_token"] = token
    assert client.post(path, data=fields).status_code == 400
    assert db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0


def test_logout_clears_identity_and_old_csrf_token(post_form, client, user_factory, protected_view):
    user_factory(email="runner@example.test")
    assert post_form("/login", email="runner@example.test", password="Password123").status_code == 303
    assert client.get(protected_view).status_code == 200
    with client.session_transaction() as state:
        old_csrf = state.get("csrf_token")
    response = post_form("/logout")
    assert response.status_code == 303 and response.location == "/login"
    with client.session_transaction() as state:
        assert "user_id" not in state
        assert "csrf_token" not in state or state["csrf_token"] != old_csrf
    assert client.get(protected_view).location == "/login"
    assert b"You have been signed out" in client.get("/login").data


def test_get_logout_cannot_change_the_session(post_form, client, user_factory):
    user = user_factory(email="runner@example.test")
    post_form("/login", email="runner@example.test", password="Password123")
    assert client.get("/logout").status_code == 405
    with client.session_transaction() as state:
        assert state["user_id"] == user["id"]


def test_login_invalidates_the_previous_csrf_token(client, csrf_token, user_factory, db):
    user_factory(email="runner@example.test")
    old_token = csrf_token()
    response = client.post("/login", data={
        "csrf_token": old_token, "email": "runner@example.test", "password": "Password123",
    })
    assert response.status_code == 303
    assert client.post("/logout", data={"csrf_token": old_token}).status_code == 400
    assert client.post("/logout").status_code == 400
    assert b"You are signed in" in client.get("/login").data


@pytest.mark.parametrize("identity", [None, 0, -1, True, "1", 2**63, {}, [], 999999])
def test_invalid_session_identity_cannot_access_protected_views(client, protected_view, identity):
    with client.session_transaction() as state:
        state["user_id"] = identity
    response = client.get(protected_view, query_string={"user_id": 1})
    assert response.status_code == 302 and response.location == "/login"
    with client.session_transaction() as state:
        assert "user_id" not in state


def test_deleted_user_is_rechecked_on_the_next_request(post_form, client, user_factory, db, protected_view):
    user = user_factory(email="runner@example.test")
    post_form("/login", email="runner@example.test", password="Password123")
    assert client.get(protected_view).json["id"] == user["id"]
    db.execute("DELETE FROM users WHERE id = ?", (user["id"],))
    assert client.get(protected_view).location == "/login"


def test_form_user_id_cannot_override_authenticated_identity(post_form, client, user_factory, protected_view):
    first = user_factory(email="first@example.test")
    second = user_factory(email="second@example.test")
    post_form("/login", email=first["email"], password="Password123")
    response = post_form(protected_view, user_id=second["id"])
    assert response.json["id"] == first["id"]
    assert client.get(protected_view, query_string={"user_id": second["id"]}).json["id"] == first["id"]


def test_internal_session_helpers_validate_user_and_refresh_cached_identity(app, user_factory):
    first, second = user_factory(), user_factory()
    with app.test_request_context():
        assert current_user() is None
        auth.login_user(first["id"])
        assert current_user_id() == first["id"]
        auth.login_user(second["id"])
        assert current_user_id() == second["id"]
        auth.logout_user()
        assert current_user() is None and current_user_id() is None
        assert "user_id" not in session
        for invalid in [True, "1", 0, 2**63, 999999]:
            with pytest.raises(ValueError):
                auth.login_user(invalid)
