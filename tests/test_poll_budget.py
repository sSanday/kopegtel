"""Tes batas waktu poll R2: tahap SNMP/optik berhenti saat anggaran poll habis."""

import asyncio

import backend.poller as poller
from collectors import optical, snmp


class _Clock:
    def __init__(self, start=0.0):
        self.now = start

    def monotonic(self):
        return self.now

    def time(self):
        return 1700000000.0


class _Oid:
    def __init__(self, value):
        self.value = value

    def __str__(self):
        return self.value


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


def test_walk_stops_after_deadline(monkeypatch):
    clock = _Clock(100.0)
    monkeypatch.setattr(snmp, "time", clock)

    async def fake_walk_cmd(*args, **kwargs):
        yield (None, 0, 0, [(_Oid("1.3.6.1"), "satu")])
        clock.now = 200.0
        yield (None, 0, 0, [(_Oid("1.3.6.2"), "dua")])

    monkeypatch.setattr(snmp.hlapi, "walk_cmd", fake_walk_cmd)

    rows = asyncio.run(
        snmp._walk(object(), object(), object(), "1.3.6", deadline=150.0)
    )

    assert rows == [("1.3.6.1", "satu")]


def test_fetch_metrics_returns_budget_error_at_deadline(monkeypatch):
    clock = _Clock(100.0)
    monkeypatch.setattr(snmp, "time", clock)
    monkeypatch.setattr(snmp, "_auth_data", lambda _config: (object(), None))
    monkeypatch.setattr(snmp.hlapi, "SnmpEngine", lambda: object())

    async def fake_create(*args, **kwargs):
        return object()

    monkeypatch.setattr(snmp.hlapi.UdpTransportTarget, "create", fake_create)

    walked = []

    async def fake_walk(engine, auth, target, oid, deadline=None):
        walked.append(oid)
        clock.now = 200.0
        return []

    monkeypatch.setattr(snmp, "_walk", fake_walk)

    result = asyncio.run(
        snmp._fetch_metrics(
            {"ip": "192.0.2.1", "port": 161, "version": "v2c", "community": "x"},
            deadline=150.0,
        )
    )

    assert result["ok"] is False
    assert result["reason"] == "budget_exceeded"
    assert walked == [snmp._OID_HR_STORAGE_TABLE]


def test_fetch_optical_snmp_returns_budget_error_at_deadline(monkeypatch):
    clock = _Clock(100.0)
    monkeypatch.setattr(snmp, "time", clock)
    monkeypatch.setattr(optical, "time", clock)
    monkeypatch.setattr(optical, "_auth_data", lambda _config: (object(), None))
    monkeypatch.setattr(optical.hlapi, "SnmpEngine", lambda: object())

    async def fake_create(*args, **kwargs):
        return object()

    monkeypatch.setattr(optical.hlapi.UdpTransportTarget, "create", fake_create)

    walked = []

    async def fake_walk(engine, auth, target, oid, deadline=None):
        walked.append(oid)
        clock.now = 200.0
        return []

    monkeypatch.setattr(optical, "_walk", fake_walk)

    result = asyncio.run(
        optical._fetch_optical_snmp(
            {"ip": "192.0.2.1", "port": 161},
            deadline=150.0,
        )
    )

    assert result["ok"] is False
    assert result["reason"] == "budget_exceeded"
    assert result["ports"] == []
    assert walked == [optical._OID_SENSOR_TYPE]


def test_run_check_body_skips_remaining_stages_after_poll_budget(fresh_db, monkeypatch):
    device_id = _mk_device(fresh_db)
    device = fresh_db.get_device(device_id, include_secrets=True)
    device["snmp_enabled"] = True
    device["mikrotik_enabled"] = True
    device["poll_interval"] = 60

    clock = _Clock(0.0)
    monkeypatch.setattr(poller, "time", clock)
    monkeypatch.setattr(poller, "_decrypted_snmp_config", lambda _device: {"ip": "192.0.2.1"})
    monkeypatch.setattr(poller, "_decrypted_mikrotik_config", lambda _device: {"ip": "192.0.2.1"})
    monkeypatch.setattr(
        poller.ping_collector,
        "check_ping",
        lambda _ip: {"ok": True, "latency_ms": 1.0},
    )

    calls = []
    seen_deadlines = {}

    def fake_check_snmp(_config, deadline=None):
        seen_deadlines["snmp"] = deadline
        clock.now = 100.0  # melewati anggaran poll 60 dtk
        return {"method": "snmp", "ok": True}

    def fake_collect_metrics(*args, **kwargs):
        calls.append("snmp_metrics")
        return {"method": "snmp", "ok": True}

    def fake_plan(*args, **kwargs):
        calls.append("mikrotik_plan")
        return {}

    def fake_mikrotik(*args, **kwargs):
        calls.append("mikrotik")
        return {"method": "mikrotik", "ok": False, "reason": "timeout"}

    def fake_optical_api(*args, **kwargs):
        calls.append("optical_mikrotik")
        return {"method": "mikrotik-optical", "ok": False, "reason": "timeout"}

    def fake_optical_snmp(*args, **kwargs):
        calls.append("optical_snmp")
        return {"method": "snmp-optical", "ok": False, "reason": "timeout", "ports": []}

    monkeypatch.setattr(poller.snmp_collector, "check_snmp", fake_check_snmp)
    monkeypatch.setattr(poller.snmp_collector, "collect_snmp_metrics", fake_collect_metrics)
    monkeypatch.setattr(poller, "_mt_due_layers", fake_plan)
    monkeypatch.setattr(poller.mikrotik_collector, "check_mikrotik", fake_mikrotik)
    monkeypatch.setattr(poller.optical_collector, "check_optical_mikrotik", fake_optical_api)
    monkeypatch.setattr(poller.optical_collector, "check_optical_snmp", fake_optical_snmp)

    timings = poller._run_check_body(device, False)

    assert calls == []
    assert seen_deadlines.get("snmp") is not None
    assert "snmp" in timings
    assert "snmp_metrics" not in timings
    assert "mikrotik_plan" not in timings
    assert "mikrotik" not in timings
    assert "optical" in timings
    assert "optical_snmp" not in timings
