"""Integrasi: evaluasi link fiber di poller membuka/menutup masalah.

Tanpa perangkat nyata — pembacaan optik diinsert lewat helper db (data tiruan
HANYA di tests/). Memverifikasi 2-pembacaan-berturut-turut untuk membuka
masalah, histeresis saat pulih, dan atribusi severity LOS.
"""

import json
import sys
from datetime import datetime, timedelta, timezone

import pytest

sys.path.insert(0, "backend")

import poller


def _device_payload():
    return {
        "name": "Uji A",
        "ip": "10.0.0.1",
        "type": "mikrotik",
        "location": "",
        "poll_interval": 60,
        "maintenance": False,
        "snmp_enabled": False,
        "snmp_version": "v2c",
        "snmp_community": None,
        "snmp_port": 161,
        "snmp_v3_user": None,
        "snmp_v3_auth_proto": "SHA",
        "snmp_v3_auth_password": None,
        "snmp_v3_priv_proto": "AES",
        "snmp_v3_priv_password": None,
        "mikrotik_enabled": False,
        "mikrotik_port": 8728,
        "mikrotik_user": None,
        "mikrotik_password": None,
        "mikrotik_ssl": False,
    }


def _seed_link(db_module, device_id, name="Link Uji", length_km=10.0, *,
               device_b_id=None, port_b=None):
    profile_id = db_module.create_optical_profile(
        {
            "name": f"Profil {name}",
            "description": "profil uji",
            "rx_warn_low": -15.0,
            "rx_crit_low": -19.0,
            "rx_warn_high": -1.0,
            "rx_crit_high": 1.0,
            "temp_warn_c": 70.0,
            "temp_crit_c": 75.0,
            "rx_sensitivity_dbm": -24.0,
            "rx_overload_dbm": 0.0,
        }
    )
    return db_module.create_fiber_link(
        {
            "name": name,
            "device_a_id": device_id,
            "port_a": "sfp-sfpplus1",
            "device_b_id": device_b_id,
            "port_b": port_b,
            "end_b_label": "ODC Pilar 12",
            "length_km": 10.0,
            "fiber_type": "SM G.652D",
            "wavelength_nm": 1310,
            "wavelength_b_nm": None,
            "splices": 0,
            "connectors": 2,
            "splitter_ratio": None,
            "profile_id": profile_id,
            "notes": "",
        }
    )


def _hourly_trend(db_module, device_id, port, start_rx, end_rx, *, hours=72, end_hours_ago=25):
    """Insert hourly readings membentuk tren linier (untuk uji prediksi)."""
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    span = hours - 1
    for i in range(hours):
        ts = now - timedelta(hours=end_hours_ago + span - i)
        rx = start_rx + (end_rx - start_rx) * (i / span)
        db_module.record_optical_readings(
            device_id,
            ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
            [
                {
                    "if_name": port,
                    "rx_dbm": rx,
                    "tx_dbm": -1.0,
                    "temp_c": 45.0,
                    "voltage_v": 3.3,
                    "bias_ma": 6.0,
                    "rx_loss": False,
                    "tx_fault": False,
                    "module_present": True,
                    "ddm_supported": True,
                }
            ],
        )


def _hourly_flat(db_module, device_id, port, rx_dbm, *, hours=24, start_hours_ago=24):
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    for i in range(hours):
        ts = now - timedelta(hours=start_hours_ago - i)
        db_module.record_optical_readings(
            device_id,
            ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
            [
                {
                    "if_name": port,
                    "rx_dbm": rx_dbm,
                    "tx_dbm": -1.0,
                    "temp_c": 45.0,
                    "voltage_v": 3.3,
                    "bias_ma": 6.0,
                    "rx_loss": False,
                    "tx_fault": False,
                    "module_present": True,
                    "ddm_supported": True,
                }
            ],
        )


def _reading(db_module, device_id, rx_dbm, rx_loss=False):
    db_module.record_optical_readings(
        device_id,
        db_module._now(),
        [
            {
                "if_name": "sfp-sfpplus1",
                "rx_dbm": rx_dbm,
                "tx_dbm": -1.0,
                "temp_c": 45.0,
                "voltage_v": 3.3,
                "bias_ma": 6.0,
                "rx_loss": rx_loss,
                "tx_fault": False,
                "module_present": True,
                "ddm_supported": True,
            }
        ],
    )


def test_rx_low_problem_requires_two_consecutive_evaluations(fresh_db):
    device_id = fresh_db.create_device(_device_payload())
    _seed_link(fresh_db, device_id, "Link RxLow")

    for _ in range(6):
        _reading(fresh_db, device_id, -25.0)  # jauh di bawah kritis (-19)
    poller._evaluate_fiber_links()
    kinds = [p["kind"] for p in fresh_db.list_problems("open", 10)]
    assert "fiber_rx_low" not in kinds, "Satu evaluasi buruk tidak boleh membuka masalah"

    poller._evaluate_fiber_links()
    kinds = [p["kind"] for p in fresh_db.list_problems("open", 10)]
    assert "fiber_rx_low" in kinds, "Dua pembacaan berturut-turut harus membuka masalah"

    problem = next(p for p in fresh_db.list_problems("open", 10) if p["kind"] == "fiber_rx_low")
    assert problem["severity"] == "high"
    assert problem["link_name"] == "Link RxLow"

    # Pulih: Rx kembali normal (histeresis: butuh ≥ warn_low + 1.0).
    for _ in range(6):
        _reading(fresh_db, device_id, -10.0)
    poller._evaluate_fiber_links()
    open_kinds = [p["kind"] for p in fresh_db.list_problems("open", 10)]
    assert "fiber_rx_low" not in open_kinds
    resolved = fresh_db.list_problems("resolved", 10)
    assert any(p["kind"] == "fiber_rx_low" for p in resolved)


def test_los_problem_opens_with_high_severity(fresh_db):
    device_id = fresh_db.create_device(_device_payload())
    _seed_link(fresh_db, device_id, "Link LOS")

    for _ in range(6):
        _reading(fresh_db, device_id, None, rx_loss=True)
    poller._evaluate_fiber_links()
    poller._evaluate_fiber_links()
    problems = fresh_db.list_problems("open", 10)
    los = [p for p in problems if p["kind"] == "fiber_los"]
    assert los, "LOS harus membuka problem fiber_los"
    assert los[0]["severity"] == "high"


def test_flap_between_evaluations_does_not_open(fresh_db):
    """Fase buruk sesaat diselingi fase baik → tidak boleh membuka masalah."""
    device_id = fresh_db.create_device(_device_payload())
    _seed_link(fresh_db, device_id, "Link Flap")

    for _ in range(3):
        for _ in range(3):  # 3 sampel -25 → rata-rata -25 (buruk)
            _reading(fresh_db, device_id, -25.0)
        poller._evaluate_fiber_links()
        for _ in range(3):  # 3 sampel -10 → rata-rata kembali -10 (baik)
            _reading(fresh_db, device_id, -10.0)
        poller._evaluate_fiber_links()
    kinds = [p["kind"] for p in fresh_db.list_problems("open", 10)]
    assert "fiber_rx_low" not in kinds


def test_poller_opens_and_resolves_fiber_predicted(fresh_db):
    """Tren Rx menurun → fiber_predicted terbuka dan tercatat; pulih → tertutup."""
    device_id = fresh_db.create_device(_device_payload())
    link_id = _seed_link(fresh_db, device_id, "Link Prediksi", length_km=33.0)

    # 3 hari data menurun -14.2 → -14.8 dB (≈ -1.4 dB/minggu, ETA ke waspada ~4 hari).
    _hourly_trend(fresh_db, device_id, "sfp-sfpplus1", -14.2, -14.8, hours=72, end_hours_ago=25)
    fresh_db.rollup_optical_hourly()

    poller._evaluate_fiber_links()
    assert "fiber_predicted" not in [p["kind"] for p in fresh_db.list_problems("open", 10)], (
        "Prediksi butuh dua evaluasi berturut-turut seperti masalah fiber lain"
    )
    first_snapshots = fresh_db.list_fiber_predictions(link_id)
    assert len(first_snapshots) == 1, (
        "Prediksi harus dicatat sejak evaluasi pertama, bukan hanya saat problem terbuka"
    )
    poller._evaluate_fiber_links()

    problems = [p for p in fresh_db.list_problems("open", 10) if p["kind"] == "fiber_predicted"]
    assert problems, "Tren menurun dalam horizon harus membuka fiber_predicted"
    assert problems[0]["link_name"] == "Link Prediksi"
    assert problems[0]["severity"] in ("average", "warning")

    snapshots = fresh_db.list_fiber_predictions(link_id)
    assert snapshots, "Snapshot prediksi per jam harus tercatat sebagai bukti laporan"
    assert len(snapshots) == 1, "Dua evaluasi dalam satu jam hanya boleh mencatat satu snapshot"
    assert snapshots[0]["side"] == "a"
    assert snapshots[0]["target"] == "warn"

    # Rx pulih ke -12 (jauh dari ambang) + tren tidak lagi menurun → masalah ditutup.
    _hourly_flat(fresh_db, device_id, "sfp-sfpplus1", -12.0, hours=24, start_hours_ago=24)
    fresh_db.rollup_optical_hourly()
    poller._evaluate_fiber_links()

    open_kinds = [p["kind"] for p in fresh_db.list_problems("open", 10)]
    assert "fiber_predicted" not in open_kinds
    resolved = [p for p in fresh_db.list_problems("resolved", 10) if p["kind"] == "fiber_predicted"]
    assert resolved, "Prediksi yang tidak lagi relevan harus ditutup, bukan menggantung"


def test_poller_resolves_predicted_problem_per_recovered_side(fresh_db):
    """Dua ujung berisiko membuka dua problem; ujung yang pulih ditutup sendiri."""
    device_a = fresh_db.create_device(_device_payload())
    payload_b = _device_payload()
    payload_b.update({"name": "Uji B", "ip": "10.0.0.2"})
    device_b = fresh_db.create_device(payload_b)
    link_id = _seed_link(
        fresh_db, device_a, "Link Dua Ujung", length_km=33.0,
        device_b_id=device_b, port_b="sfp-sfpplus1",
    )

    _hourly_trend(fresh_db, device_a, "sfp-sfpplus1", -14.2, -14.8)
    _hourly_trend(fresh_db, device_b, "sfp-sfpplus1", -14.2, -14.8)
    fresh_db.rollup_optical_hourly()

    poller._evaluate_fiber_links()
    poller._evaluate_fiber_links()
    opened = [
        p for p in fresh_db.list_problems("open", 20)
        if p["kind"] == "fiber_predicted" and p["link_id"] == link_id
    ]
    assert {p["device_id"] for p in opened} == {device_a, device_b}

    # Ujung B pulih jauh dari ambang; ujung A tetap menurun.
    _hourly_flat(fresh_db, device_b, "sfp-sfpplus1", -12.0, hours=24, start_hours_ago=24)
    fresh_db.rollup_optical_hourly()
    poller._evaluate_fiber_links()

    still_open = [
        p for p in fresh_db.list_problems("open", 20)
        if p["kind"] == "fiber_predicted" and p["link_id"] == link_id
    ]
    assert [p["device_id"] for p in still_open] == [device_a], (
        "Ujung yang masih berisiko harus tetap terbuka"
    )
    resolved = [
        p for p in fresh_db.list_problems("resolved", 20)
        if p["kind"] == "fiber_predicted" and p["link_id"] == link_id
    ]
    assert [p["device_id"] for p in resolved] == [device_b], (
        "Problem ujung B harus ditutup saat ujung B pulih"
    )


def test_poller_predicted_problem_deduped_and_alerted_once(fresh_db, monkeypatch):
    """Evaluasi berulang memperbarui problem yang sama tanpa alert ulang."""
    device_id = fresh_db.create_device(_device_payload())
    link_id = _seed_link(fresh_db, device_id, "Link Dedupe", length_km=33.0)
    _hourly_trend(fresh_db, device_id, "sfp-sfpplus1", -14.2, -14.8)
    fresh_db.rollup_optical_hourly()

    dispatched = []
    monkeypatch.setattr(
        poller, "_dispatch_fiber_problem",
        lambda *args, **kwargs: dispatched.append(args[1]),
    )

    poller._evaluate_fiber_links()  # konfirmasi pertama
    poller._evaluate_fiber_links()  # membuka problem
    first = [
        p for p in fresh_db.list_problems("open", 20)
        if p["kind"] == "fiber_predicted" and p["link_id"] == link_id
    ]
    assert len(first) == 1

    for _ in range(3):
        poller._evaluate_fiber_links()

    after = [
        p for p in fresh_db.list_problems("open", 20)
        if p["kind"] == "fiber_predicted" and p["link_id"] == link_id
    ]
    assert len(after) == 1, "Evaluasi berulang tidak boleh menggandakan problem"
    assert after[0]["id"] == first[0]["id"]
    assert after[0]["started_at"] == first[0]["started_at"]
    assert dispatched.count("fiber_predicted") == 1, (
        "Alert hanya dikirim saat problem pertama kali dibuka"
    )


def test_open_problem_updates_predicted_severity_in_place(fresh_db):
    """ETA berubah: problem yang sama diperbarui, bukan dibuat ulang."""
    device_id = fresh_db.create_device(_device_payload())
    link_id = _seed_link(fresh_db, device_id, "Link Update")

    pid1, is_new1 = fresh_db.open_problem(
        device_id, "fiber_predicted", "warning", "ETA 8 hari", link_id=link_id
    )
    pid2, is_new2 = fresh_db.open_problem(
        device_id, "fiber_predicted", "average", "ETA 6 hari", link_id=link_id
    )

    assert is_new1 is True
    assert is_new2 is False
    assert pid2 == pid1
    problem = next(p for p in fresh_db.list_problems("open", 10) if p["id"] == pid1)
    assert problem["severity"] == "average"
    assert problem["message"] == "ETA 6 hari"


def test_poller_caches_prediction_metrics(fresh_db):
    """Cache optical_link_state harus memuat field prediksi untuk summary."""
    device_id = fresh_db.create_device(_device_payload())
    link_id = _seed_link(fresh_db, device_id, "Link Cache Prediksi", length_km=33.0)
    _hourly_trend(
        fresh_db, device_id, "sfp-sfpplus1", -14.2, -14.8,
        hours=72, end_hours_ago=25,
    )
    fresh_db.rollup_optical_hourly()

    poller._evaluate_fiber_links()

    state = fresh_db.get_link_state(link_id)
    assert state is not None
    metrics = json.loads(state["metrics"])
    assert metrics["predicted_days_a"] is not None
    assert 0 < metrics["predicted_days_a"] <= 14
    assert metrics["predicted_target_a"] == "warn"
    assert metrics["predicted_threshold_a"] == pytest.approx(-15.0)
    assert metrics["predicted_slope_a"] < 0
