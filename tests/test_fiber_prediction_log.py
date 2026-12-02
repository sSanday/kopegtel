"""Tes DB riwayat prediksi fiber: snapshot per jam, append-only, cache tetap."""

import sys
from datetime import datetime, timedelta, timezone

import pytest

sys.path.insert(0, "backend")

import db


def _device_payload():
    return {
        "name": "Uji Prediksi",
        "ip": "10.0.0.9",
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


def _seed_link(db_module):
    device_id = db_module.create_device(_device_payload())
    profile_id = db_module.create_optical_profile(
        {
            "name": "Profil Prediksi",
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
    link_id = db_module.create_fiber_link(
        {
            "name": "Link Prediksi",
            "device_a_id": device_id,
            "port_a": "sfp-sfpplus1",
            "device_b_id": None,
            "port_b": None,
            "end_b_label": "ODC Uji",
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
    return device_id, link_id


def _record_side(db_module, device_id, link_id, side, if_name="sfp-sfpplus1"):
    return db_module.record_fiber_prediction_if_due(
        link_id,
        side,
        device_id,
        if_name,
        -14.2,
        -1.4,
        "warn",
        -15.0,
        4.0,
        "average",
    )


def _record(db_module, device_id, link_id):
    return _record_side(db_module, device_id, link_id, "a")


def _backdate(db_module, row_id, *, minutes=0, days=0):
    ts = (datetime.now(timezone.utc) - timedelta(minutes=minutes, days=days)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    with db_module.transaction() as conn:
        conn.execute(
            "UPDATE fiber_prediction_log SET evaluated_at = ? WHERE id = ?",
            (ts, row_id),
        )
    return ts


def test_snapshot_prediction_does_not_overwrite_link_cache(fresh_db):
    device_id, link_id = _seed_link(fresh_db)
    fresh_db.save_link_state(
        link_id,
        consec={"fiber_predicted": 2},
        status="warn",
        metrics={
            "rx_a_dbm": -14.2,
            "predicted_days_a": 4.0,
            "predicted_target_a": "warn",
        },
        ts="2026-12-01T00:00:00Z",
    )
    cache_before = fresh_db.get_link_state(link_id)
    assert cache_before is not None

    assert _record(fresh_db, device_id, link_id) is True

    snapshots = fresh_db.list_fiber_predictions(link_id)
    assert len(snapshots) == 1
    snap = snapshots[0]
    assert snap["link_id"] == link_id
    assert snap["side"] == "a"
    assert snap["device_id"] == device_id
    assert snap["if_name"] == "sfp-sfpplus1"
    assert snap["rx_dbm"] == pytest.approx(-14.2)
    assert snap["slope_db_per_week"] == pytest.approx(-1.4)
    assert snap["target"] == "warn"
    assert snap["threshold_dbm"] == pytest.approx(-15.0)
    assert snap["days"] == pytest.approx(4.0)
    assert snap["severity"] == "average"
    assert snap["evaluated_at"]
    assert fresh_db.get_link_state(link_id) == cache_before, (
        "Insert log prediksi tidak boleh menimpa cache optical_link_state"
    )


def test_snapshot_is_limited_to_once_per_hour(fresh_db):
    device_id, link_id = _seed_link(fresh_db)

    assert _record(fresh_db, device_id, link_id) is True
    assert _record(fresh_db, device_id, link_id) is False, (
        "Evaluasi kedua dalam satu jam tidak boleh menambah snapshot"
    )
    snapshots = fresh_db.list_fiber_predictions(link_id)
    assert len(snapshots) == 1
    first_id = snapshots[0]["id"]

    _backdate(fresh_db, first_id, minutes=61)

    assert _record(fresh_db, device_id, link_id) is True, (
        "Setelah interval >60 menit, snapshot baru harus ditulis"
    )
    snapshots = fresh_db.list_fiber_predictions(link_id)
    assert len(snapshots) == 2, "Snapshot lama tidak boleh ditimpa"
    assert snapshots[0]["id"] != first_id
    assert first_id in [row["id"] for row in snapshots]

    assert _record(fresh_db, device_id, link_id) is False, (
        "Evaluasi setelah snapshot kedua tetap harus ditahan selama satu jam"
    )
    assert len(fresh_db.list_fiber_predictions(link_id)) == 2


def test_side_input_is_normalized(fresh_db):
    device_id, link_id = _seed_link(fresh_db)

    assert _record_side(fresh_db, device_id, link_id, "A") is True

    rows = fresh_db.list_fiber_predictions(link_id)
    assert len(rows) == 1
    assert rows[0]["side"] == "a"
    assert fresh_db.list_fiber_predictions(link_id, side="a")[0]["id"] == rows[0]["id"]


def test_prediction_logs_are_bucketed_per_side(fresh_db):
    device_id, link_id = _seed_link(fresh_db)

    assert _record_side(fresh_db, device_id, link_id, "a", "sfp-sfpplus1") is True
    assert _record_side(fresh_db, device_id, link_id, "b", "sfp-sfpplus2") is True, (
        "Sisi B harus punya bucket sendiri, bukan tertahan snapshot sisi A"
    )
    assert _record_side(fresh_db, device_id, link_id, "a", "sfp-sfpplus1") is False
    assert _record_side(fresh_db, device_id, link_id, "b", "sfp-sfpplus2") is False

    rows = fresh_db.list_fiber_predictions(link_id)
    assert len(rows) == 2
    assert {row["side"] for row in rows} == {"a", "b"}


def test_snapshot_interval_uses_minutes_not_seconds(fresh_db):
    device_id, link_id = _seed_link(fresh_db)
    assert _record(fresh_db, device_id, link_id) is True
    row_id = fresh_db.list_fiber_predictions(link_id)[0]["id"]

    _backdate(fresh_db, row_id, minutes=30)

    assert _record(fresh_db, device_id, link_id) is False, (
        "Snapshot 30 menit lalu masih berada dalam interval 60 menit"
    )
    assert len(fresh_db.list_fiber_predictions(link_id)) == 1


def test_retention_removes_old_snapshot_but_keeps_latest(fresh_db):
    device_id, link_id = _seed_link(fresh_db)
    assert _record(fresh_db, device_id, link_id) is True
    old_id = fresh_db.list_fiber_predictions(link_id)[0]["id"]

    _backdate(fresh_db, old_id, days=2)

    assert _record(fresh_db, device_id, link_id) is True
    new_id = fresh_db.list_fiber_predictions(link_id)[0]["id"]
    assert new_id != old_id

    fresh_db.set_fiber_settings({"fiber_prediction_retention_days": 1})
    fresh_db.purge_old_data()

    remaining = fresh_db.list_fiber_predictions(link_id)
    ids = [row["id"] for row in remaining]
    assert old_id not in ids, "Snapshot lebih tua dari retensi harus dihapus"
    assert len(remaining) == 1
    assert remaining[0]["id"] == new_id
