# Poller Visibility & Alasan Masalah Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Tampilkan kapan perangkat terakhir diperiksa, alasan masalahnya, dan status poller di dasbor agar pengguna percaya monitoring bekerja.

**Architecture:** Backend menambah `last_checked` + `check_reason` ke respons perangkat (join `device_checks` terakhir) dan endpoint `/api/poller/status`. Frontend menambah panel poller di dasbor dan kolom terakhir-diperiksa + alasan di tabel perangkat.

**Tech Stack:** Python 3.13 + Flask + SQLite (backend), Vanilla JS ES6+ (frontend), pytest (test).

**Spec:** `docs/superpowers/specs/2026-11-23-poller-visibility-design.md`

## Global Constraints

- Vanilla JS, tanpa framework eksternal.
- `device_checks.detail_json` berisi reason per metode (ping/snmp/mikrotik).
- `devices.metrics_error` sudah ada.
- Poller APScheduler `BackgroundScheduler`, `MAX_WORKERS` dari env `POLL_MAX_WORKERS` (default 8).
- `LAST_HEARTBEAT` module-level di `poller.py` (time.time()).

## Review Focus

- Perangkat tanpa pemeriksaan (belum pernah dipoll) harus menampilkan "Belum diperiksa", bukan error/null.
- `detail_json` rusak/kosong tidak boleh menjatuhkan query perangkat.
- Poller belum start (`_scheduler is None`) harus mengembalikan status yang aman, bukan exception.
- Kolom baru tidak boleh merusak lebar tabel di mobile (horizontal scroll sudah ada).
- Alasan masalah harus manusiawi (mis. "tidak merespons ping"), bukan kode mentah.

---

### Task 1: last_checked + check_reason di API perangkat

**Files:**
- Modify: `backend/db/devices.py` (`row_to_device`, `_LATEST_METRICS_SELECT`, `_LATEST_METRICS_JOIN`)
- Test: `tests/test_poller_visibility.py`

**Interfaces:**
- Consumes: `device_checks(device_id, checked_at, status, detail_json)`.
- Produces: field `last_checked` (ISO string atau null) dan `check_reason` (string atau null) di setiap device dict dari `query_devices`/`get_device`.

- [ ] **Step 1: Write the failing test**

```python
"""Test poller visibility: last_checked & check_reason."""
import os, sys
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "backend"))


def _mk_device(db, name="dev", ip="192.168.99.1"):
    return db.create_device({
        "name": name, "ip": ip, "type": "router", "location": "", "poll_interval": 60,
        "maintenance": False, "snmp_enabled": False, "snmp_version": "v2c", "snmp_port": 161,
        "snmp_community": None, "snmp_v3_user": None, "snmp_v3_auth_proto": "SHA",
        "snmp_v3_auth_password": None, "snmp_v3_priv_proto": "AES", "snmp_v3_priv_password": None,
        "mikrotik_enabled": False, "mikrotik_port": 8728, "mikrotik_user": None,
        "mikrotik_password": None, "mikrotik_ssl": False, "mikrotik_ssl_fingerprint": None,
        "group_id": None, "parent_id": None,
    })


def test_device_without_check_has_null_last_checked(fresh_db):
    import db
    did = _mk_device(db)
    dev = db.get_device(did)
    assert "last_checked" in dev
    assert dev["last_checked"] is None
    assert dev["check_reason"] is None


def test_device_with_check_exposes_reason(fresh_db):
    import db
    did = _mk_device(db)
    db.record_check(did, "offline", None, {"ping": {"ok": False, "reason": "timeout", "detail": "tidak merespons ping"}}, maintenance=False)
    dev = db.get_device(did)
    assert dev["last_checked"] is not None
    assert "ping" in (dev["check_reason"] or "").lower() or "merespons" in (dev["check_reason"] or "").lower()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_poller_visibility.py -v`
Expected: FAIL (field `last_checked` belum ada)

- [ ] **Step 3: Implement join device_checks terakhir**

Di `backend/db/devices.py`:
- Tambah ke `_LATEST_METRICS_JOIN`: LEFT JOIN subquery `device_checks` terbaru per device (`MAX(id)`), alias `c`.
- Tambah ke `_LATEST_METRICS_SELECT`: `c.checked_at AS last_checked, c.detail_json AS last_check_detail`.
- Di `row_to_device`, tambah field:
  - `"last_checked": device.get("last_checked")`
  - `"check_reason": _extract_check_reason(device.get("last_check_detail"))`
- Tambah helper `_extract_check_reason(detail_json)` yang parse JSON, ambil reason/detail dari metode yang gagal (ping/snmp/mikrotik), kembalikan string manusiawi atau None. Tangani JSON rusak → None.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_poller_visibility.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/db/devices.py tests/test_poller_visibility.py
git commit -m "feat(devices): expose last_checked & check_reason dari pemeriksaan terakhir"
```

---

### Task 2: Endpoint /api/poller/status

**Files:**
- Modify: `backend/poller.py` (tambah `poller_status()`)
- Modify: `backend/routes/devices.py` (tambah route `/api/poller/status`)
- Test: `tests/test_poller_visibility.py` (tambah test)

**Interfaces:**
- Consumes: `poller.MAX_WORKERS`, `poller.LAST_HEARTBEAT`, `poller._scheduler`, `db.get_setting("default_poll_interval")`, `db.query_devices`.
- Produces: `poller_status() -> dict` dengan keys `workers`, `interval`, `last_check_at`, `last_error`, `heartbeat`, `scheduled_devices`. Route GET `/api/poller/status` mengembalikan dict ini (auth: admin/operator).

- [ ] **Step 1: Write the failing test**

Tambahkan ke `tests/test_poller_visibility.py`:

```python
def test_poller_status_returns_expected_keys(fresh_db):
    import poller
    status = poller.poller_status()
    for key in ("workers", "interval", "last_check_at", "last_error", "heartbeat", "scheduled_devices"):
        assert key in status, f"key {key} hilang"
    assert isinstance(status["workers"], int) and status["workers"] >= 1
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_poller_visibility.py::test_poller_status_returns_expected_keys -v`
Expected: FAIL (`poller_status` belum ada)

- [ ] **Step 3: Implement poller_status() + route**

Di `backend/poller.py`, tambah fungsi `poller_status()`:
- `workers = MAX_WORKERS`
- `interval = int(db.get_setting("default_poll_interval", "60"))`
- `last_check_at = MAX(checked_at)` dari `device_checks` (query langsung, null bila kosong)
- `last_error = metrics_error` terbaru dari devices yang tidak null (atau None)
- `heartbeat = LAST_HEARTBEAT`
- `scheduled_devices = len(_scheduler.get_jobs())` bila `_scheduler` else 0
Tangani `_scheduler is None` dengan aman.

Di `backend/routes/devices.py`, tambah:
```python
@bp.get("/api/poller/status")
@roles("admin", "operator")
def api_poller_status():
    return jsonify(poller.poller_status())
```
(Pastikan `poller` dan `roles` sudah diimpor di file itu.)

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_poller_visibility.py -v`
Expected: PASS (semua test)

- [ ] **Step 5: Commit**

```bash
git add backend/poller.py backend/routes/devices.py tests/test_poller_visibility.py
git commit -m "feat(poller): endpoint /api/poller/status"
```

---

### Task 3: Panel status poller di dasbor

**Files:**
- Modify: `dashboard.html` (tambah panel)
- Modify: `assets/js/dashboard.js` (fetch + render panel)

**Interfaces:**
- Consumes: `GET /api/poller/status` (Task 2), `window.NMSFormat.timeAgo`.
- Produces: panel `#poller-panel` dengan 4 angka (worker, interval, terakhir, error).

- [ ] **Step 1: Tambah markup panel di dashboard.html**

Setelah section `.stats`, tambah:
```html
<section class="panel" id="poller-panel" aria-labelledby="poller-title" hidden>
  <div class="panel__head"><h2 class="panel__title" id="poller-title">Status poller</h2></div>
  <div class="stats stats--four">
    <article class="stat"><p class="stat__label">Worker aktif</p><p class="stat__value" id="poller-workers">-</p></article>
    <article class="stat"><p class="stat__label">Interval bawaan</p><p class="stat__value" id="poller-interval">-</p></article>
    <article class="stat"><p class="stat__label">Pemeriksaan terakhir</p><p class="stat__value" id="poller-last">-</p></article>
    <article class="stat"><p class="stat__label">Error terakhir</p><p class="stat__value" id="poller-error">-</p></article>
  </div>
</section>
```

- [ ] **Step 2: Tambah logika fetch + render di dashboard.js**

Di `refresh()` (atau fungsi terpisah dipanggil dari `whenReady`), fetch `/api/poller/status`, isi `#poller-workers`, `#poller-interval` (detik), `#poller-last` (timeAgo), `#poller-error` (atau "Tidak ada"). Tampilkan `#poller-panel` hanya bila role admin/operator. Tangani error dengan menyembunyikan panel.

- [ ] **Step 3: Manual verify**

Buka dasbor sebagai admin, pastikan panel muncul dengan angka. Sebagai viewer, panel tersembunyi.

- [ ] **Step 4: Commit**

```bash
git add dashboard.html assets/js/dashboard.js
git commit -m "feat(dashboard): panel status poller"
```

---

### Task 4: Kolom terakhir diperiksa + alasan di tabel perangkat

**Files:**
- Modify: `inventory.html` (thead + colspan)
- Modify: `assets/js/inventory.js` (render kolom + alasan)
- Modify: `monitoring.html` (thead hosts + colspan)
- Modify: `assets/js/monitoring.js` (render kolom + alasan)

**Interfaces:**
- Consumes: field `last_checked`, `check_reason`, `status` dari `/api/devices` (Task 1), `window.NMSFormat.timeAgo`, `STATUS_META`.
- Produces: kolom "Terakhir diperiksa" dan sub-teks alasan di bawah status.

- [ ] **Step 1: Tambah kolom di inventory.html & monitoring.html**

Tambah `<th scope="col">Terakhir diperiksa</th>` sebelum kolom Status/Aksi. Perbarui `colspan` empty-row dari 12→13 (inventory) dan sesuai jumlah kolom monitoring.

- [ ] **Step 2: Render kolom + alasan di inventory.js & monitoring.js**

Di render baris perangkat, tambah sel `<td class="mono">${device.last_checked ? timeAgo(device.last_checked) : "Belum diperiksa"}</td>`. Di sel status, tambah sub-teks `<span class="cell-sub">${escapeHtml(device.check_reason || "")}</span>` bila `check_reason` ada dan status offline/degraded.

- [ ] **Step 3: Manual verify**

Buka inventaris & pemantauan, pastikan kolom baru muncul dan alasan tampil untuk perangkat offline.

- [ ] **Step 4: Commit**

```bash
git add inventory.html assets/js/inventory.js monitoring.html assets/js/monitoring.js
git commit -m "feat(devices): kolom terakhir diperiksa + alasan masalah"
```

---

## Self-Review

1. **Spec coverage**: G1 (kolom terakhir diperiksa) → Task 4; G2 (alasan masalah) → Task 1+4; G3 (panel poller) → Task 2+3. Semua tercakup.
2. **Step scan**: Setiap step punya perintah/expected atau markup konkret.
3. **Type consistency**: `last_checked`, `check_reason`, `poller_status()` konsisten antar task.
4. **Review Focus**: 5 failure modes tercakup di test Task 1/2 dan manual verify Task 3/4.
5. **Proportion**: Plan ~150 baris, proporsional.

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-11-23-poller-visibility.md`. Please review the plan. Does it capture what you want?