# Riwayat Prediksi Fiber — Verifikasi & Tes DB Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Membuktikan tabel `fiber_prediction_log` dan fungsi DB-nya mencatat snapshot prediksi paling banyak sekali per jam per link/ujung, tanpa menimpa cache `optical_link_state`.

**Architecture:** Implementasi produksi sudah ada di commit `858d063` (skema di `backend/db/schema.py`, fungsi di `backend/db/fiber.py`, integrasi poller di `backend/poller.py`, retensi di `backend/db/settings.py`). Pekerjaan ini menambahkan tes DB-level yang mengunci perilaku tersebut; tidak ada perubahan perilaku produksi kecuali tes menemukan bug.

**Tech Stack:** Python 3.11+, Flask, SQLite, pytest.

**Spec:** `docs/superpowers/specs/2026-11-24-pilot-fiber-prediction-design.md` §8.2.3

## Global Constraints

- Timestamp disimpan UTC dengan format `YYYY-MM-DDTHH:MM:SSZ` (`db._now()`).
- Nama tabel: `fiber_prediction_log`; kolom: `id, link_id, side, device_id, if_name, evaluated_at, rx_dbm, slope_db_per_week, target, threshold_dbm, days, severity`.
- Snapshot hanya ditulis saat prediksi ada; maksimal sekali per 60 menit per `(link_id, side)`.
- Log prediksi adalah append-only dan tidak boleh mengubah `optical_link_state`.
- Retensi mengikuti `fiber_prediction_retention_days` (default 180 hari).
- Jalankan tes dengan `.\.venv\Scripts\python.exe -m pytest ...`.

## Review Focus

- Dua evaluasi berturut-turut dalam satu jam tidak boleh menambah baris kedua.
- Insert log tidak boleh mengubah isi/`updated_at` cache `optical_link_state`.
- Setelah interval >60 menit, snapshot baru harus ditulis, bukan menimpa baris lama.
- Retensi hanya menghapus baris yang lebih tua dari batas, bukan snapshot terbaru.
- `side` dinormalisasi ke huruf kecil (`a`/`b`) dan nilai prediksi tersimpan apa adanya.

---

### Task 1: Tes snapshot, rate-limit per jam, dan cache

**Files:**
- Create: `tests/test_fiber_prediction_log.py`
- Test: `tests/test_fiber_prediction_log.py`

**Interfaces:**
- Consumes: `db.create_device(payload) -> int`, `db.create_optical_profile(data) -> int`, `db.create_fiber_link(data) -> int`, `db.save_link_state(link_id, *, consec, status, metrics, ts)`, `db.get_link_state(link_id) -> dict | None`, `db.record_fiber_prediction_if_due(link_id, side, device_id, if_name, rx_dbm, slope_db_per_week, target, threshold_dbm, days, severity, min_interval_minutes=60) -> bool`, `db.list_fiber_predictions(link_id=None, side=None, since=None, limit=200) -> list[dict]`.
- Produces: tes karakterisasi untuk perilaku yang sudah ada; tidak ada API baru.

- [ ] **Step 1: Write the failing test**

Buat `tests/test_fiber_prediction_log.py` dengan helper perangkat/link dan dua tes:

```python
"""Tes DB riwayat prediksi fiber: snapshot per jam, append-only, cache tetap."""

import sys
from datetime import datetime, timedelta, timezone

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


def _record(db_module, device_id, link_id):
    return db_module.record_fiber_prediction_if_due(
        link_id,
        "a",
        device_id,
        "sfp-sfpplus1",
        -14.2,
        -1.4,
        "warn",
        -15.0,
        4.0,
        "average",
    )


def test_snapshot_prediction_does_not_overwrite_link_cache(fresh_db):
    device_id, link_id = _seed_link(fresh_db)
    fresh_db.save_link_state(
        link_id,
        consec={"fiber_predicted": 2},
        status="warn",
        metrics={"rx_a_dbm": -14.2, "predicted_days_a": 4.0, "predicted_target_a": "warn"},
        ts="2026-12-01T00:00:00Z",
    )
    cache_before = fresh_db.get_link_state(link_id)

    assert _record(fresh_db, device_id, link_id) is True

    snapshots = fresh_db.list_fiber_predictions(link_id)
    assert len(snapshots) == 1
    snap = snapshots[0]
    assert snap["link_id"] == link_id
    assert snap["side"] == "a"
    assert snap["device_id"] == device_id
    assert snap["if_name"] == "sfp-sfpplus1"
    assert snap["target"] == "warn"
    assert snap["threshold_dbm"] == -15.0
    assert snap["days"] == 4.0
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

    old_ts = (datetime.now(timezone.utc) - timedelta(minutes=61)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    with fresh_db.transaction() as conn:
        conn.execute(
            "UPDATE fiber_prediction_log SET evaluated_at = ? WHERE id = ?",
            (old_ts, first_id),
        )

    assert _record(fresh_db, device_id, link_id) is True, (
        "Setelah interval >60 menit, snapshot baru harus ditulis"
    )
    snapshots = fresh_db.list_fiber_predictions(link_id)
    assert len(snapshots) == 2, "Snapshot lama tidak boleh ditimpa"
    assert snapshots[0]["id"] > first_id
```

- [ ] **Step 2: Run test to verify it fails (atau lulus sebagai karakterisasi)**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_fiber_prediction_log.py -q`

Expected: kedua tes PASS karena implementasi sudah ada. Jika FAIL, baca pesan dan perbaiki kode produksi minimal di `backend/db/fiber.py` sebelum lanjut.

- [ ] **Step 3: Perbaiki hanya jika tes menunjukkan bug**

Jika `test_snapshot_prediction_does_not_overwrite_link_cache` gagal karena cache berubah, hapus tulisan cache dari jalur log. Jika rate-limit gagal, perbaiki query `record_fiber_prediction_if_due` agar memakai `evaluated_at` terbaru per `(link_id, side)`.

- [ ] **Step 4: Run test to verify it passes**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_fiber_prediction_log.py -q`

Expected: `2 passed`.

- [ ] **Step 5: Commit**

```bash
git add tests/test_fiber_prediction_log.py
git commit -m "test(fiber): kunci snapshot prediksi per jam tanpa menimpa cache"
```

### Task 2: Tes retensi riwayat prediksi

**Files:**
- Modify: `tests/test_fiber_prediction_log.py`

**Interfaces:**
- Consumes: `db.set_fiber_settings({"fiber_prediction_retention_days": 1})`, `db.purge_old_data()`, `db.list_fiber_predictions(link_id)`.
- Produces: bukti retensi tidak menghapus snapshot terbaru.

- [ ] **Step 1: Write the failing test**

Tambahkan tes:

```python
def test_retention_removes_old_snapshot_but_keeps_latest(fresh_db):
    device_id, link_id = _seed_link(fresh_db)
    assert _record(fresh_db, device_id, link_id) is True
    old_id = fresh_db.list_fiber_predictions(link_id)[0]["id"]

    old_ts = (datetime.now(timezone.utc) - timedelta(days=2)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    with fresh_db.transaction() as conn:
        conn.execute(
            "UPDATE fiber_prediction_log SET evaluated_at = ? WHERE id = ?",
            (old_ts, old_id),
        )

    assert _record(fresh_db, device_id, link_id) is True
    fresh_db.set_fiber_settings({"fiber_prediction_retention_days": 1})
    fresh_db.purge_old_data()

    remaining = fresh_db.list_fiber_predictions(link_id)
    assert [row["id"] for row in remaining] != [old_id]
    assert len(remaining) == 1
```

- [ ] **Step 2: Run test to verify it fails (atau lulus)**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_fiber_prediction_log.py::test_retention_removes_old_snapshot_but_keeps_latest -q`

Expected: PASS. Jika FAIL, perbaiki query retensi di `backend/db/settings.py` (`DELETE FROM fiber_prediction_log WHERE evaluated_at < ?`).

- [ ] **Step 3: Run the complete file**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_fiber_prediction_log.py -q`

Expected: `3 passed`.

- [ ] **Step 4: Commit**

```bash
git add tests/test_fiber_prediction_log.py
git commit -m "test(fiber): retensi riwayat prediksi menyisakan snapshot terbaru"
```

### Task 3: Verifikasi suite terdampak

**Files:**
- Test: `tests/test_fiber_poller.py`, `tests/test_fiber_predict.py`, `tests/test_fiber_predict_api.py`, `tests/test_pilot_report.py`, `tests/test_fiber_prediction_log.py`

- [ ] **Step 1: Jalankan suite fiber + laporan**

Run:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_fiber_prediction_log.py tests/test_fiber_poller.py tests/test_fiber_predict.py tests/test_fiber_predict_api.py tests/test_pilot_report.py -q
```

Expected: semua PASS (45 tes: 3 baru + 42 lama).

- [ ] **Step 2: Periksa tidak ada perubahan tak terkait**

Run: `git status --short`

Expected: hanya `tests/test_fiber_prediction_log.py` (dan file rencana ini) yang baru; tidak ada perubahan tak terkait dari tugas ini.

- [ ] **Step 3: Commit jika belum**

```bash
git add tests/test_fiber_prediction_log.py
git commit -m "test(fiber): verifikasi riwayat prediksi fiber"
```
