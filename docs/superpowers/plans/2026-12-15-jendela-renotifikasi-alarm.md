# Jendela re-notifikasi alarm per perangkat+jenis — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Alarm untuk `(device_id, kind)` yang sama tidak dikirim ulang dalam jendela 15 menit yang dapat diatur, tanpa menyembunyikan alarm pertama atau alarm perangkat/jenis lain.

**Architecture:** Setting baru `notification_renotify_minutes` (default 15, `0` = nonaktif), helper query di `db/alerts.py` yang membaca pengiriman sukses terakhir dari `action_log`, dan gate di `alerts.dispatch_problem()` sebelum aturan kirim langsung dieksekusi. Aturan eskalasi tidak tersentuh.

**Tech Stack:** Python, Flask, SQLite (`action_log`, `problems`), pytest.

**Spec:** `docs/superpowers/specs/2026-12-15-jendela-renotifikasi-alarm-design.md`

## Global Constraints

- Tanpa perubahan skema/tabel.
- Hanya `action_log.status = 'sent'` yang dihitung; `failed`, `skipped`, dan uji kirim (`problem_id` NULL) tidak dihitung.
- Aturan dengan `escalation_policy_id` tidak boleh dilewati oleh gate.
- Setting default `"15"`, rentang valid `0..1440`, `0` menonaktifkan gate.
- Pesan log `action_log` memakai status `skipped` dan frasa "jendela re-notifikasi".
- Tidak mengubah storm gate yang sudah ada.

## Review Focus

- Uji kirim kanal (`problem_id` NULL) tidak boleh menekan alarm berikutnya.
- Pengiriman gagal tidak boleh menekan alarm berikutnya.
- Perangkat atau `kind` berbeda tidak boleh saling menekan.
- Pengiriman terakhir yang lebih tua dari jendela tidak boleh menekan.
- Aturan eskalasi harus tetap registrasi meski gate aktif.

---

### Task 1: Setting `notification_renotify_minutes`

**Files:**
- Modify: `backend/db/settings.py:295`
- Modify: `backend/routes/admin.py:285` dan `backend/routes/admin.py:310`
- Test: `tests/test_alerts_renotify.py` (create)

**Interfaces:**
- Consumes: tidak ada.
- Produces: `db.get_setting("notification_renotify_minutes")` → `"15"` secara default; `PUT /api/settings` menerima `0..1440` dan menolak nilai di luar rentang dengan HTTP 400.

- [ ] **Step 1: Write the failing test**

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_alerts_renotify.py -v`
Expected: `test_renotify_setting_default_is_15` FAIL (`None != '15'`); test range FAIL karena nilai di luar rentang masih diterima (200, bukan 400).

- [ ] **Step 3: Implement setting dan validasi**

Di `backend/db/settings.py`, setelah baris `"notification_storm_threshold": "5",` tambahkan:

```python
    "notification_renotify_minutes": "15",
```

Di `backend/routes/admin.py`, tambahkan `"notification_renotify_minutes"` ke himpunan `int_keys` (setelah `"notification_storm_threshold"`), dan tambahkan ke `int_ranges`:

```python
        "notification_renotify_minutes": (0, 1440),
```

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv\Scripts\python.exe -m pytest tests/test_alerts_renotify.py -v`
Expected: 3 PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/db/settings.py backend/routes/admin.py tests/test_alerts_renotify.py
git commit -m "feat(alarm): tambah setting jendela re-notifikasi"
```

---

### Task 2: Helper `db.last_sent_for_device_kind`

**Files:**
- Modify: `backend/db/alerts.py:263` (setelah `add_action_log`)
- Test: `tests/test_alerts_renotify.py`

**Interfaces:**
- Consumes: `action_log` (ts, device_id, problem_id, status), `problems.kind`.
- Produces: `db.last_sent_for_device_kind(device_id, kind, since_ts) -> str | None` — timestamp `YYYY-MM-DDTHH:MM:SSZ` pengiriman sukses terakhir untuk pasangan tersebut, atau `None`.

- [ ] **Step 1: Write the failing test**

Tambahkan helper dan test berikut ke `tests/test_alerts_renotify.py`:

```python
import alerts  # noqa: E402
from datetime import datetime, timedelta, timezone  # noqa: E402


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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_alerts_renotify.py::test_last_sent_ignores_failed_other_kind_test_send_and_old -v`
Expected: FAIL dengan `AttributeError: module 'db' has no attribute 'last_sent_for_device_kind'`.

- [ ] **Step 3: Implement helper**

Di `backend/db/alerts.py`, setelah `add_action_log`:

```python
def last_sent_for_device_kind(device_id, kind, since_ts):
    """Timestamp kirim sukses terakhir untuk pasangan perangkat+jenis, atau None."""
    with _lock:
        row = get_conn().execute(
            """
            SELECT MAX(a.ts) AS last_ts
            FROM action_log a
            JOIN problems p ON p.id = a.problem_id
            WHERE a.device_id = ? AND p.kind = ? AND a.status = 'sent' AND a.ts >= ?
            """,
            (device_id, kind, since_ts),
        ).fetchone()
    return row["last_ts"] if row and row["last_ts"] else None
```

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv\Scripts\python.exe -m pytest tests/test_alerts_renotify.py -v`
Expected: 4 PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/db/alerts.py tests/test_alerts_renotify.py
git commit -m "feat(alarm): tambah query pengiriman terakhir per perangkat+jenis"
```

---

### Task 3: Gate di `alerts.dispatch_problem`

**Files:**
- Modify: `backend/alerts.py:16` (import `timedelta`)
- Modify: `backend/alerts.py:276` (helper `_renotify_minutes`)
- Modify: `backend/alerts.py:352` (`dispatch_problem`)
- Test: `tests/test_alerts_renotify.py`

**Interfaces:**
- Consumes: `db.last_sent_for_device_kind` (Task 2), `notification_renotify_minutes` (Task 1).
- Produces: `alerts._renotify_minutes() -> int` (0..1440); `dispatch_problem` mencatat `action_log` status `skipped` untuk aturan langsung yang tertahan.

- [ ] **Step 1: Write the failing tests**

Tambahkan helper rule dan lima test berikut ke `tests/test_alerts_renotify.py`:

```python
@pytest.fixture(autouse=True)
def _reset_storm():
    alerts._STORM["entries"].clear()
    alerts._STORM["active_until"] = 0.0
    yield
    alerts._STORM["entries"].clear()
    alerts._STORM["active_until"] = 0.0


def _mk_rule_fixture(fresh_db, escalation_policy_id=None):
    channel_id = fresh_db.create_channel(
        "rnt-wh", "webhook",
        {"url": "https://hooks.contoh.test/x", "preset": "generic",
         "secret": "", "headers": {}, "max_response_bytes": 512},
        True,
    )
    template_id = fresh_db.create_template("rnt-tpl", "Problem {perangkat}: {pesan}")
    return fresh_db.create_rule({
        "name": "rnt-rule", "min_severity": "information",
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
    _stub_send(monkeypatch)
    device_id = _mk_device(fresh_db)
    channel_id = fresh_db.create_channel(
        "rnt-esc", "telegram", {"bot_token": "token-dummy", "chat_id": "1"}, True
    )
    policy_id = fresh_db.create_policy({
        "name": "rnt-policy", "steps": [
            {"delay_minutes": 0, "target_type": "channel", "target_id": channel_id},
        ],
    })
    _mk_rule_fixture(fresh_db, escalation_policy_id=policy_id)

    first, _ = fresh_db.open_problem(device_id, "device_down", "high", "mati")
    _dispatch(fresh_db, device_id, "device_down", first)
    fresh_db.resolve_problem(device_id, "device_down")
    second, _ = fresh_db.open_problem(device_id, "device_down", "high", "mati lagi")
    _dispatch(fresh_db, device_id, "device_down", second)

    with fresh_db._lock:
        row = fresh_db.get_conn().execute(
            "SELECT detail FROM action_log WHERE problem_id = ? ORDER BY id DESC LIMIT 1",
            (second,),
        ).fetchone()
    assert row["detail"].startswith("Eskalasi dijadwalkan")
```

Catatan: `_mk_rule_fixture` mengembalikan `rule_id`; test yang tidak membutuhkannya cukup memanggil fungsi tanpa menugaskan hasil.

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv\Scripts\python.exe -m pytest tests/test_alerts_renotify.py -v`
Expected: `test_second_problem_same_device_kind_is_suppressed` FAIL (`len(calls) == 2`, bukan 1). `test_zero_window_disables_suppression`, `test_different_device_or_kind_still_sends`, dan `test_escalation_rule_still_registers_during_window` sudah PASS karena gate belum ada; itu wajar.

- [ ] **Step 3: Implement gate**

Di `backend/alerts.py` baris 16, ubah import:

```python
from datetime import datetime, timedelta, timezone
```

Setelah `_storm_threshold`, tambahkan:

```python
def _renotify_minutes():
    try:
        value = int(db.get_setting("notification_renotify_minutes", "15"))
    except (TypeError, ValueError):
        value = 15
    return min(1440, max(0, value))
```

Di `dispatch_problem`, setelah blok `if storm is not None:` dan sebelum `outcomes = []`:

```python
    window = _renotify_minutes()
    recent = None
    if window > 0:
        since = (datetime.now(timezone.utc) - timedelta(minutes=window)).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
        recent = db.last_sent_for_device_kind(device["id"], problem.get("kind"), since)
```

Di dalam `for rule in matched:` (baris pertama loop), sebelum cabang eskalasi:

```python
        if recent and not rule.get("escalation_policy_id"):
            db.add_action_log(
                rule["id"], rule.get("channel_id"), device["id"], problem["id"],
                "skipped",
                f"Dalam jendela re-notifikasi {window} menit (kirim sukses terakhir {recent}).",
            )
            outcomes.append((rule["id"], False, "Dalam jendela re-notifikasi"))
            continue
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv\Scripts\python.exe -m pytest tests/test_alerts_renotify.py -v`
Expected: 9 PASS.

- [ ] **Step 5: Red-green proof — revert gate, confirm red, restore**

Revert hanya blok gate di `dispatch_problem` (biarkan setting dan helper), jalankan:

Run: `.venv\Scripts\python.exe -m pytest tests/test_alerts_renotify.py::test_second_problem_same_device_kind_is_suppressed -v`
Expected: FAIL (`assert 2 == 1`). Lalu pulihkan gate dan jalankan ulang; Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add backend/alerts.py tests/test_alerts_renotify.py
git commit -m "feat(alarm): tekan alarm berulang dalam jendela re-notifikasi"
```

---

### Task 4: Verifikasi penuh dan changelog rc.2

**Files:**
- Modify: `CHANGELOG.md`
- Test: seluruh suite

**Interfaces:**
- Consumes: seluruh perubahan Task 1-3.
- Produces: entri changelog `v1.0.0-rc.2`; bukti suite lulus untuk dasar tag.

- [ ] **Step 1: Jalankan seluruh suite**

Run: `.venv\Scripts\python.exe -m pytest -q`
Expected: semua test PASS, 0 failure. Catat jumlah dan durasi.

- [ ] **Step 2: Tambahkan entri changelog**

Di `CHANGELOG.md`, tambahkan bagian `## [v1.0.0-rc.2]` di atas `v1.0.0-rc.1` dengan isi:

```markdown
### Ditambahkan
- Jendela re-notifikasi alarm per perangkat+jenis (`notification_renotify_minutes`,
  default 15 menit, `0` = nonaktif) agar gangguan flapping tidak mengirim alarm berulang.

### Catatan
- Aturan berbasis kebijakan eskalasi tidak terpengaruh; pengulangannya tetap diatur
  `repeat_minutes` kebijakan.
```

- [ ] **Step 3: Commit changelog**

```bash
git add CHANGELOG.md
git commit -m "docs(changelog): tambahkan changelog v1.0.0-rc.2"
```

Tag `v1.0.0-rc.2` dibuat pada alur verifikasi rilis terpisah, bukan di task ini.

---

### Task 5: Perbaikan pasca-review

**Files:**
- Modify: `backend/db/alerts.py` (`last_sent_for_device_kind`)
- Modify: `backend/alerts.py` (urutan gate, short-circuit query, komentar)
- Modify: `backend/db/settings.py` (komentar pengelompokan)
- Modify: `tools/pilot_report.py` (`_first_production_alert_times`)
- Modify: `tests/test_alerts_renotify.py`, `tests/test_pilot_report.py`
- Modify: `CHANGELOG.md`, `docs/TEMUAN.md`, `docs/PROGRES.md`, `laporan/contoh-template-dan-rule.md`

**Interfaces:**
- `db.last_sent_for_device_kind(device_id, kind, since_ts, exclude_problem_id=None)` — problem yang sedang didispatch tidak dihitung sebagai bukti, agar `cooldown_seconds` aturan ingest tetap berlaku untuk problem yang sama.
- `alerts.dispatch_problem` — gate berjalan setelah cabang eskalasi dan pemeriksaan template/kanal, sehingga miskonfigurasi tetap tercatat sebagai `failed`/`Kanal dinonaktifkan`.
- `tools/pilot_report._first_production_alert_times` — hanya baris `status='sent'` yang dihitung.

- [ ] **Step 1: Test RED untuk kesetaraan spec**

Tambahkan ke `tests/test_alerts_renotify.py`:
- `test_same_problem_after_cooldown_still_sends`: dispatch problem yang sama dua kali tanpa resolve → dua kiriman.
- Perluas `test_last_sent_ignores_failed_other_kind_test_send_and_old`: baris `failed` dan `problem_id NULL` dibuat sebagai baris terbaru; assertion `exclude_problem_id` mengembalikan `None`.
- `test_escalation_rule_still_registers_during_window`: seed baris `sent` dalam jendela untuk pasangan yang sama sebelum dispatch aturan eskalasi.
- `test_renotify_minutes_falls_back_and_clamps`: nilai tidak valid → 15, negatif → 0, besar → 1440.
- `test_disabled_channel_wins_over_window`: kanal dinonaktifkan + ada kiriman dalam jendela → detail `Kanal dinonaktifkan.`

Tambahkan ke `tests/test_pilot_report.py`: baris `failed` lebih awal dan problem dengan hanya `skipped` tidak menghasilkan latensi.

- [ ] **Step 2: Jalankan test, pastikan RED**

Run: `.venv\Scripts\python.exe -m pytest tests/test_alerts_renotify.py tests/test_pilot_report.py -q`
Expected: test baru gagal karena perilaku lama.

- [ ] **Step 3: Implementasi**

- `last_sent_for_device_kind`: tambah parameter `exclude_problem_id` dan klausa `AND a.problem_id <> ?`.
- `dispatch_problem`: hitung `recent` hanya bila ada aturan langsung; panggil helper dengan `exclude_problem_id=problem.get("id")`; pindahkan blok gate ke dalam loop setelah cabang eskalasi dan setelah pemeriksaan template/kanal, tepat sebelum `render_template`; hapus guard `not rule.get("escalation_policy_id")`; tambah komentar bahwa baca-lalu-kirim tidak atomik.
- `pilot_report._first_production_alert_times`: tambah `AND status = 'sent'`.
- Rapikan komentar setting dan changelog.

- [ ] **Step 4: Red-green proof per perilaku**

- Hapus sementara `exclude_problem_id` → `test_same_problem_after_cooldown_still_sends` FAIL, pulihkan → PASS.
- Pindahkan gate sebelum cabang eskalasi → `test_escalation_rule_still_registers_during_window` FAIL, pulihkan → PASS.
- Hapus `status = 'sent'` → test latensi pilot FAIL, pulihkan → PASS.

- [ ] **Step 5: Suite penuh dan dokumen**

Run: `.venv\Scripts\python.exe -m pytest -q`
Expected: seluruh test PASS. Perbarui `CHANGELOG.md`, `docs/TEMUAN.md`, `docs/PROGRES.md`, `laporan/contoh-template-dan-rule.md`, lalu commit termasuk spec dan plan yang sebelumnya untracked.
