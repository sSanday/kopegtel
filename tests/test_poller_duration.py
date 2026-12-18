"""Tes pengukuran durasi poll per perangkat (task audit terbatas)."""

import logging

import backend.poller as poller
import db


def _mk_device(db_module, name="dev", ip="192.168.99.1"):
    return db_module.create_device({
        "name": name, "ip": ip, "type": "router", "location": "", "poll_interval": 60,
        "maintenance": False, "snmp_enabled": False, "snmp_version": "v2c", "snmp_port": 161,
        "snmp_community": None, "snmp_v3_user": None, "snmp_v3_auth_proto": "SHA",
        "snmp_v3_auth_password": None, "snmp_v3_priv_proto": "AES", "snmp_v3_priv_password": None,
        "mikrotik_enabled": False, "mikrotik_port": 8728, "mikrotik_user": None,
        "mikrotik_password": None, "mikrotik_ssl": False, "mikrotik_ssl_fingerprint": None,
        "group_id": None, "parent_id": None,
    })


def test_poll_duration_recorded_per_device(monkeypatch):
    monkeypatch.setattr(
        db, "get_device", lambda device_id, include_secrets=True: {"id": device_id, "ip": "127.0.0.1"}
    )
    monkeypatch.setattr(poller, "_run_check_body", lambda device, force_mikrotik=False: None)

    poller.run_check(42)

    duration = poller.poll_duration(42)
    assert duration is not None
    assert duration >= 0


def test_run_check_body_returns_stage_timings(fresh_db, monkeypatch):
    device_id = _mk_device(fresh_db)
    device = fresh_db.get_device(device_id, include_secrets=True)
    monkeypatch.setattr(poller.ping_collector, "check_ping", lambda _ip: {"ok": True, "latency_ms": 1.0})

    timings = poller._run_check_body(device, False)

    assert isinstance(timings, dict)
    for key in ("ping", "status", "record_check", "record_metrics", "problems", "optical"):
        assert key in timings, f"tahap {key} tidak terukur"
        assert timings[key] >= 0


def test_run_check_warning_includes_stage_timings(monkeypatch, caplog):
    monkeypatch.setattr(
        db,
        "get_device",
        lambda device_id, include_secrets=True: {
            "id": device_id, "ip": "127.0.0.1", "poll_interval": 60,
        },
    )
    monkeypatch.setattr(
        poller,
        "_run_check_body",
        lambda device, force_mikrotik=False: {"ping": 0.25, "optical": 61.5},
    )

    class FakeTime:
        def __init__(self):
            self._monotonic = iter([100.0, 162.0])

        def monotonic(self):
            return next(self._monotonic)

        @staticmethod
        def time():
            return 1700000000.0

    monkeypatch.setattr(poller, "time", FakeTime())

    with caplog.at_level(logging.WARNING, logger="nms.poller"):
        poller.run_check(42)

    warning = next(
        record for record in caplog.records
        if record.name == "nms.poller" and record.levelno == logging.WARNING
    )
    message = warning.getMessage()
    assert "melewati interval 60 detik" in message
    assert "ping=0.250s" in message
    assert "optical=61.500s" in message
