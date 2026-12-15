"""Jendela re-notifikasi alarm: setting, helper, dan gate dispatch."""

import os
import sys
from datetime import datetime, timedelta, timezone

import pytest
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "backend"))

import app as app_module  # noqa: E402
import alerts  # noqa: E402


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


def _mk_device(fresh_db, name="rnt-dev", ip="192.0.2.90"):
    return fresh_db.create_device({
        "name": name, "ip": ip, "type": "mikrotik", "location": "",
        "poll_interval": 60, "group_id": None, "parent_id": None, "maintenance": False,
        "snmp_enabled": False, "snmp_version": "v2c", "snmp_port": 161,
        "snmp_v3_auth_proto": "SHA", "snmp_v3_priv_proto": "AES",
        "mikrotik_enabled": False, "mikrotik_port": 8728,
        "mikrotik_user": None, "mikrotik_password": None, "mikrotik_ssl": False,
    })


def _insert_action_log(fresh_db, ts, device_id, problem_id, status, detail="uji"):
    with fresh_db.transaction() as conn:
        conn.execute(
            "INSERT INTO action_log (ts, rule_id, channel_id, device_id, problem_id, status, detail)"
            " VALUES (?,?,?,?,?,?,?)",
            (ts, None, None, device_id, problem_id, status, detail),
        )


def _iso(minutes_ago):
    return (datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )


def test_last_sent_ignores_failed_other_kind_test_send_and_old(fresh_db):
    device_id = _mk_device(fresh_db)
    down_id, _ = fresh_db.open_problem(device_id, "device_down", "high", "mati")
    latency_id, _ = fresh_db.open_problem(device_id, "high_latency", "warning", "lambat")
    cutoff = _iso(15)

    recent_down = _iso(1)
    recent_latency = _iso(2)
    _insert_action_log(fresh_db, recent_down, device_id, down_id, "sent")
    _insert_action_log(fresh_db, recent_latency, device_id, latency_id, "sent")
    _insert_action_log(fresh_db, _iso(3), device_id, down_id, "failed")
    _insert_action_log(fresh_db, _iso(1), device_id, None, "sent")      # uji kirim
    _insert_action_log(fresh_db, _iso(40), device_id, down_id, "sent")  # di luar jendela

    assert fresh_db.last_sent_for_device_kind(device_id, "device_down", cutoff) == recent_down
    assert fresh_db.last_sent_for_device_kind(device_id, "high_latency", cutoff) == recent_latency
    assert fresh_db.last_sent_for_device_kind(device_id + 999, "device_down", cutoff) is None
