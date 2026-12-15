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
    _insert_action_log(fresh_db, _iso(0), device_id, down_id, "failed")   # terbaru
    _insert_action_log(fresh_db, _iso(0), device_id, None, "sent")        # uji kirim terbaru
    _insert_action_log(fresh_db, _iso(40), device_id, down_id, "sent")    # di luar jendela

    assert fresh_db.last_sent_for_device_kind(device_id, "device_down", cutoff) == recent_down
    assert fresh_db.last_sent_for_device_kind(device_id, "high_latency", cutoff) == recent_latency
    assert fresh_db.last_sent_for_device_kind(device_id + 999, "device_down", cutoff) is None
    assert fresh_db.last_sent_for_device_kind(
        device_id, "device_down", cutoff, exclude_problem_id=down_id
    ) is None
    assert fresh_db.last_sent_for_device_kind(
        device_id, "device_down", cutoff, exclude_problem_id=None
    ) == recent_down


@pytest.fixture(autouse=True)
def _reset_storm():
    alerts._STORM["entries"].clear()
    alerts._STORM["active_until"] = 0.0
    yield
    alerts._STORM["entries"].clear()
    alerts._STORM["active_until"] = 0.0


def _mk_rule_fixture(fresh_db, escalation_policy_id=None, suffix="a"):
    channel_id = fresh_db.create_channel(
        f"rnt-wh-{suffix}", "webhook",
        {"url": "https://hooks.contoh.test/x", "preset": "generic",
         "secret": "", "headers": {}, "max_response_bytes": 512},
        True,
    )
    template_id = fresh_db.create_template(f"rnt-tpl-{suffix}", "Problem {perangkat}: {pesan}")
    return fresh_db.create_rule({
        "name": f"rnt-rule-{suffix}", "min_severity": "information",
        "group_id": None, "device_id": None,
        "channel_id": channel_id, "template_id": template_id,
        "escalation_policy_id": escalation_policy_id, "enabled": True,
    })


def _stub_send(monkeypatch):
    calls = []

    def fake(channel, config, subject, text, problem=None):
        calls.append(subject)
        return True, "Terkirim (uji).", 1

    monkeypatch.setattr(alerts, "_send_via_channel", fake)
    return calls


def _dispatch(fresh_db, device_id, kind, problem_id, severity="high", message="gangguan"):
    return alerts.dispatch_problem({
        "id": problem_id, "device_id": device_id, "kind": kind,
        "severity": severity, "message": message,
    })


def test_second_problem_same_device_kind_is_suppressed(fresh_db, monkeypatch):
    calls = _stub_send(monkeypatch)
    device_id = _mk_device(fresh_db)
    _mk_rule_fixture(fresh_db)

    first, _ = fresh_db.open_problem(device_id, "device_down", "high", "mati")
    _dispatch(fresh_db, device_id, "device_down", first)
    fresh_db.resolve_problem(device_id, "device_down")
    second, _ = fresh_db.open_problem(device_id, "device_down", "high", "mati lagi")
    _dispatch(fresh_db, device_id, "device_down", second)

    assert len(calls) == 1
    with fresh_db._lock:
        row = fresh_db.get_conn().execute(
            "SELECT status, detail FROM action_log WHERE problem_id = ? ORDER BY id DESC LIMIT 1",
            (second,),
        ).fetchone()
    assert row["status"] == "skipped"
    assert "jendela re-notifikasi" in row["detail"]


def test_same_problem_after_cooldown_still_sends(fresh_db, monkeypatch):
    calls = _stub_send(monkeypatch)
    device_id = _mk_device(fresh_db)
    _mk_rule_fixture(fresh_db)

    problem_id, _ = fresh_db.open_problem(device_id, "device_down", "high", "mati")
    _dispatch(fresh_db, device_id, "device_down", problem_id)
    _dispatch(fresh_db, device_id, "device_down", problem_id)

    assert len(calls) == 2


def test_different_device_or_kind_still_sends(fresh_db, monkeypatch):
    calls = _stub_send(monkeypatch)
    device_a = _mk_device(fresh_db, "rnt-a", "192.0.2.91")
    device_b = _mk_device(fresh_db, "rnt-b", "192.0.2.92")
    _mk_rule_fixture(fresh_db)

    down_a, _ = fresh_db.open_problem(device_a, "device_down", "high", "mati")
    _dispatch(fresh_db, device_a, "device_down", down_a)
    latency_a, _ = fresh_db.open_problem(device_a, "high_latency", "warning", "lambat")
    _dispatch(fresh_db, device_a, "high_latency", latency_a, "warning")
    down_b, _ = fresh_db.open_problem(device_b, "device_down", "high", "mati")
    _dispatch(fresh_db, device_b, "device_down", down_b)

    assert len(calls) == 3


def test_delivery_older_than_window_still_sends(fresh_db, monkeypatch):
    calls = _stub_send(monkeypatch)
    device_id = _mk_device(fresh_db)
    _mk_rule_fixture(fresh_db)
    old_problem, _ = fresh_db.open_problem(device_id, "device_down", "high", "lama")
    fresh_db.resolve_problem(device_id, "device_down")
    _insert_action_log(fresh_db, _iso(20), device_id, old_problem, "sent")

    new_problem, _ = fresh_db.open_problem(device_id, "device_down", "high", "baru")
    _dispatch(fresh_db, device_id, "device_down", new_problem)

    assert len(calls) == 1


def test_zero_window_disables_suppression(fresh_db, monkeypatch):
    calls = _stub_send(monkeypatch)
    fresh_db.set_settings({"notification_renotify_minutes": "0"})
    device_id = _mk_device(fresh_db)
    _mk_rule_fixture(fresh_db)

    first, _ = fresh_db.open_problem(device_id, "device_down", "high", "mati")
    _dispatch(fresh_db, device_id, "device_down", first)
    fresh_db.resolve_problem(device_id, "device_down")
    second, _ = fresh_db.open_problem(device_id, "device_down", "high", "mati lagi")
    _dispatch(fresh_db, device_id, "device_down", second)

    assert len(calls) == 2


def test_escalation_rule_still_registers_during_window(fresh_db, monkeypatch):
    calls = _stub_send(monkeypatch)
    device_id = _mk_device(fresh_db)
    channel_id = fresh_db.create_channel(
        "rnt-esc", "telegram", {"bot_token": "token-dummy", "chat_id": "1"}, True
    )
    policy_id = fresh_db.create_policy({
        "name": "rnt-policy", "steps": [
            {"delay_minutes": 0, "target_type": "channel", "target_id": channel_id},
        ],
    })
    _mk_rule_fixture(fresh_db, suffix="direct")
    _mk_rule_fixture(fresh_db, escalation_policy_id=policy_id, suffix="esc")

    old, _ = fresh_db.open_problem(device_id, "device_down", "high", "lama")
    fresh_db.resolve_problem(device_id, "device_down")
    _insert_action_log(fresh_db, _iso(1), device_id, old, "sent")

    second, _ = fresh_db.open_problem(device_id, "device_down", "high", "mati lagi")
    _dispatch(fresh_db, device_id, "device_down", second)

    with fresh_db._lock:
        rows = fresh_db.get_conn().execute(
            "SELECT detail FROM action_log WHERE problem_id = ? ORDER BY id", (second,)
        ).fetchall()
    details = [row["detail"] for row in rows]
    assert any(detail.startswith("Eskalasi dijadwalkan") for detail in details)
    assert any("jendela re-notifikasi" in detail for detail in details)
    assert calls == []


def test_renotify_minutes_falls_back_and_clamps(monkeypatch):
    cases = (("abc", 15), (None, 15), ("-5", 0), ("5000", 1440), ("30", 30))
    for raw, expected in cases:
        monkeypatch.setattr(
            alerts.db, "get_setting", lambda key, default=None, _raw=raw: _raw
        )
        assert alerts._renotify_minutes() == expected


def test_disabled_channel_wins_over_window(fresh_db, monkeypatch):
    calls = _stub_send(monkeypatch)
    device_id = _mk_device(fresh_db)
    _mk_rule_fixture(fresh_db)
    with fresh_db.transaction() as conn:
        conn.execute("UPDATE notification_channels SET enabled=0 WHERE name='rnt-wh-a'")

    old, _ = fresh_db.open_problem(device_id, "device_down", "high", "lama")
    fresh_db.resolve_problem(device_id, "device_down")
    _insert_action_log(fresh_db, _iso(1), device_id, old, "sent")

    problem_id, _ = fresh_db.open_problem(device_id, "device_down", "high", "baru")
    _dispatch(fresh_db, device_id, "device_down", problem_id)

    with fresh_db._lock:
        row = fresh_db.get_conn().execute(
            "SELECT detail FROM action_log WHERE problem_id = ? ORDER BY id DESC LIMIT 1",
            (problem_id,),
        ).fetchone()
    assert row["detail"] == "Kanal dinonaktifkan."
    assert calls == []


def test_missing_template_logs_failure_over_window(fresh_db, monkeypatch):
    calls = _stub_send(monkeypatch)
    device_id = _mk_device(fresh_db)
    _mk_rule_fixture(fresh_db)
    old, _ = fresh_db.open_problem(device_id, "device_down", "high", "lama")
    fresh_db.resolve_problem(device_id, "device_down")
    _insert_action_log(fresh_db, _iso(1), device_id, old, "sent")
    monkeypatch.setattr(alerts.db, "get_template", lambda template_id: None)

    problem_id, _ = fresh_db.open_problem(device_id, "device_down", "high", "baru")
    _dispatch(fresh_db, device_id, "device_down", problem_id)

    with fresh_db._lock:
        row = fresh_db.get_conn().execute(
            "SELECT status, detail FROM action_log WHERE problem_id = ? ORDER BY id DESC LIMIT 1",
            (problem_id,),
        ).fetchone()
    assert row["status"] == "failed"
    assert row["detail"] == "Template atau kanal aturan ini sudah tidak ada."
    assert calls == []
