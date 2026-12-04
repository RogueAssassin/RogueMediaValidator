import importlib
import sys

import pytest
from fastapi.testclient import TestClient

from app.auth import (
    REMEMBER_SECONDS,
    LoginThrottle,
    SessionSigner,
    safe_next,
)

USER, PASSWORD = "operator", "correct horse battery"


def test_session_survives_restart_and_dies_with_the_password(tmp_path):
    key = tmp_path / "session.key"
    token, lifetime = SessionSigner(key, PASSWORD).issue(USER, remember=True, now=1000)
    assert lifetime == REMEMBER_SECONDS
    # A new process reads the same key file, so the sign-in is still valid.
    assert SessionSigner(key, PASSWORD).verify(token, now=2000) == USER
    # Changing the admin password signs everyone out.
    assert SessionSigner(key, "another password").verify(token, now=2000) is None


def test_session_rejects_tampering_and_expiry(tmp_path):
    signer = SessionSigner(tmp_path / "session.key", PASSWORD)
    token, lifetime = signer.issue(USER, remember=False, now=1000)
    assert signer.verify(token, now=1000 + lifetime + 1) is None
    payload, _, signature = token.rpartition(".")
    assert signer.verify(payload + "." + "0" * len(signature), now=2000) is None
    assert signer.verify("garbage", now=2000) is None
    assert signer.verify(None, now=2000) is None


def test_safe_next_only_allows_local_paths():
    assert safe_next("/quarantine") == "/quarantine"
    for bad in ("//evil.example", "https://evil.example", "/\\evil", "evil", "", None):
        assert safe_next(bad) == "/settings"


def test_throttle_locks_then_recovers():
    throttle = LoginThrottle(limit=3, lockout=60)
    for _ in range(3):
        throttle.failure("a", now=100)
    assert throttle.retry_after("a", now=110) > 0
    assert throttle.retry_after("a", now=200) == 0
    assert throttle.retry_after("someone-else", now=110) == 0


@pytest.fixture
def site(tmp_path, monkeypatch):
    from app.config import get_settings

    monkeypatch.setenv("RMV_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("RMV_ADMIN_USERNAME", USER)
    monkeypatch.setenv("RMV_ADMIN_PASSWORD", PASSWORD)
    get_settings.cache_clear()
    sys.modules.pop("app.main", None)
    main = importlib.import_module("app.main")
    yield main, TestClient(main.app)
    get_settings.cache_clear()
    sys.modules.pop("app.main", None)


def sign_in(client, **extra):
    form = {"username": USER, "password": PASSWORD, "next": "/quarantine", **extra}
    return client.post("/login", data=form, follow_redirects=False)


def test_settings_sends_visitors_to_the_sign_in_page(site):
    _, client = site
    response = client.get("/settings", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/login?next=/settings"
    page = client.get("/login").text
    assert 'autocomplete="username"' in page
    assert 'autocomplete="current-password"' in page


def test_wrong_password_is_refused_with_a_plain_message(site):
    _, client = site
    response = sign_in(client, password="nope")
    assert response.status_code == 401
    assert "didn&#39;t match" in response.text or "didn't match" in response.text
    assert "rmv_session" not in response.headers.get("set-cookie", "")


def test_remembered_sign_in_is_a_long_lived_cookie_that_unlocks_admin_pages(site):
    _, client = site
    response = sign_in(client, remember="1")
    assert response.status_code == 303
    assert response.headers["location"] == "/quarantine"
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie
    assert f"max-age={REMEMBER_SECONDS}" in cookie
    assert "secure" not in cookie
    assert client.get("/settings", follow_redirects=False).status_code == 200


def test_session_only_sign_in_has_no_max_age_and_https_adds_secure(site):
    _, client = site
    response = client.post(
        "/login",
        data={"username": USER, "password": PASSWORD},
        headers={"X-Forwarded-Proto": "https"},
        follow_redirects=False,
    )
    cookie = response.headers["set-cookie"].lower()
    assert "max-age" not in cookie
    assert "secure" in cookie


def test_sign_out_clears_the_session(site):
    _, client = site
    sign_in(client, remember="1")
    assert client.get("/settings", follow_redirects=False).status_code == 200
    assert client.post("/logout", follow_redirects=False).status_code == 303
    assert client.get("/settings", follow_redirects=False).status_code == 303


def test_login_cannot_redirect_off_site(site):
    _, client = site
    response = sign_in(client, next="//evil.example")
    assert response.headers["location"] == "/settings"


def test_repeated_failures_lock_the_form_for_a_minute(site):
    _, client = site
    for _ in range(5):
        assert sign_in(client, password="nope").status_code == 401
    locked = sign_in(client)
    assert locked.status_code == 429
    assert "Too many attempts" in locked.text


def test_basic_auth_still_works_for_scripts(site):
    _, client = site
    assert client.get("/api/admin/settings", auth=(USER, PASSWORD)).status_code == 200
    response = client.get("/api/admin/settings")
    assert response.status_code == 401
    assert "www-authenticate" in response.headers
    browser = client.get("/api/admin/settings", headers={"Sec-Fetch-Site": "same-origin"})
    assert browser.status_code == 401
    assert "www-authenticate" not in browser.headers
