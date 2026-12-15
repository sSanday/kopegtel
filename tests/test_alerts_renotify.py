"""Jendela re-notifikasi alarm: setting, helper, dan gate dispatch."""

import os
import sys

import pytest
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "backend"))

import app as app_module  # noqa: E402


@pytest.fixture()
def client():
    app_module.app.config["TESTING"] = True
    with app_module.app.test_client() as client:
        yield client


def _admin_csrf(client, fresh_db):
    fresh_db.create_user(
        "rnt-admin", generate_password_hash("rnt-admin-pw"),
        role="admin", must_change_password=0,
    )
    response = client.post(
        "/api/login", json={"username": "rnt-admin", "password": "rnt-admin-pw"}
    )
    assert response.status_code == 200, response.get_json()
    return response.get_json()["csrf_token"]


def test_renotify_setting_default_is_15(fresh_db):
    assert fresh_db.get_setting("notification_renotify_minutes") == "15"


def test_renotify_setting_accepts_zero(client, fresh_db):
    csrf = _admin_csrf(client, fresh_db)
    response = client.put(
        "/api/settings", json={"notification_renotify_minutes": 0},
        headers={"X-CSRF-Token": csrf},
    )
    assert response.status_code == 200
    assert fresh_db.get_setting("notification_renotify_minutes") == "0"


def test_renotify_setting_rejects_out_of_range(client, fresh_db):
    csrf = _admin_csrf(client, fresh_db)
    for value in (-1, 1441):
        response = client.put(
            "/api/settings", json={"notification_renotify_minutes": value},
            headers={"X-CSRF-Token": csrf},
        )
        assert response.status_code == 400, value
        assert "0 dan 1440" in response.get_json()["error"]
