# Peta Topologi Kanvas Operasional Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Membangun ulang panel Peta di halaman Pemantauan menjadi kanvas topologi dengan inspector yang selalu tampil, keadaan relasi kosong yang jujur, filter di klien, dan editor uplink langsung dari inspector.

**Architecture:** Data tetap dari `GET /api/topology`. Endpoint baru `PATCH /api/devices/<id>/uplink` hanya menulis `parent_id` dan memakai validasi siklus yang sama dengan form perangkat. Frontend memakai vanilla JS yang sudah ada, merender SVG dari `parent_id`, dan menambahkan inspector di sisi kanan. Tidak ada library baru.

**Tech Stack:** Python 3.11+, Flask, SQLite, pytest, HTML5, CSS3, ES6+.

**Spec:** `docs/superpowers/specs/2026-12-07-topologi-kanvas-operasional-design.md`

## Global Constraints

- Tanpa framework, CDN, font eksternal, atau library graf baru.
- Warna hanya dari `assets/css/tokens.css`. Jangan menambah token warna baru.
- Semua teks UI berbahasa Indonesia, kalimat aktif, tanpa em dash.
- Status tidak boleh dibedakan hanya lewat warna.
- Target sentuh minimal 44px pada layar sentuh.
- Semua permintaan mutasi wajib CSRF dan hanya untuk admin/operator.
- Jangan mengubah kredensial atau field perangkat lain saat menyimpan uplink.
- Hormati `prefers-reduced-motion`.
- Perintah uji: `.venv\Scripts\python.exe -m pytest tests/ -q`
- Perintah route map: `.venv\Scripts\python.exe tools\route_map.py <file-luar-repo>`

## Review Focus

- Induk berada di luar grup atau di luar 60 perangkat yang ditampilkan: inspector tetap menampilkan `parent_name`, tidak ada garis palsu, dan tidak ada error.
- Uplink menunjuk perangkat yang sudah dihapus: tampil "Uplink tidak ditemukan (#id)" dan pengguna bisa mengosongkannya.
- Percobaan siklus panjang atau siklus diri sendiri: ditolak 400, tidak ada perubahan `parent_id`, dan tidak ada audit sukses.
- Viewer: tidak melihat kontrol edit dan tetap ditolak 403 bila memanggil endpoint langsung.
- Muat ulang otomatis saat ada pilihan uplink yang belum disimpan: pilihan pengguna tidak hilang.
- Filter status, pencarian, dan toggle tanpa uplink menghasilkan nol perangkat: tampil keadaan kosong dengan aksi yang benar, bukan kanvas kosong tanpa penjelasan.
- Nama perangkat atau IP berisi karakter HTML: tidak boleh menjadi markup.

---

### Task 1: Endpoint Uplink dan Nama Induk di Topologi

**Files:**
- Modify: `backend/routes/devices.py:65-125` (helper validasi) dan setelah `api_update_device` (`backend/routes/devices.py:317`)
- Modify: `backend/db/devices.py:307-383` (fungsi update) dan `backend/db/devices.py:798-809` (`topology_rows`)
- Create: `tests/test_device_uplink.py`
- Modify: `docs/route-map.baseline.txt`

**Interfaces:**
- Consumes: `_parse_optional_id`, `db.get_device`, `db.create_group`, `db.update_device_uplink`.
- Produces:
  - `_validate_uplink(parent_id: int | None, device_id: int | None = None) -> str | None`
  - `db.update_device_uplink(device_id: int, parent_id: int | None) -> bool`
  - `PATCH /api/devices/<int:device_id>/uplink`, body `{"parent_id": <int|null>}`, respons `{"device": <dict>}`.
  - `db.topology_rows()` menambah kolom `parent_name`.
  - `GET /api/topology` node menambah `parent_name`.

- [x] **Step 1: Tulis tes backend yang gagal**

Buat `tests/test_device_uplink.py`:

```python
"""Tes endpoint uplink topologi dan nama induk di /api/topology."""

import os
import sys

import pytest
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "backend"))

import app as app_module  # noqa: E402

PASSWORD = os.environ["NMS_TEST_PASSWORD"]


def _payload(name, ip, parent_id=None, group_id=None):
    return {
        "name": name,
        "ip": ip,
        "type": "server",
        "location": "",
        "poll_interval": 60,
        "group_id": group_id,
        "parent_id": parent_id,
        "maintenance": False,
        "snmp_enabled": False,
        "snmp_version": "v2c",
        "snmp_port": 161,
        "snmp_v3_auth_proto": "SHA",
        "snmp_v3_priv_proto": "AES",
        "mikrotik_enabled": False,
        "mikrotik_port": 8728,
        "mikrotik_user": None,
        "mikrotik_password": None,
        "mikrotik_ssl": False,
    }


def _user(fresh_db, username, role):
    fresh_db.create_user(
        username,
        generate_password_hash(PASSWORD),
        role=role,
        must_change_password=0,
    )


def _login(client, username):
    response = client.post("/api/login", json={"username": username, "password": PASSWORD})
    assert response.status_code == 200, response.get_json()
    return response.get_json()["csrf_token"]


@pytest.fixture()
def client():
    app_module.app.config["TESTING"] = True
    with app_module.app.test_client() as client:
        yield client


def test_patch_uplink_sets_and_clears_parent(client, fresh_db):
    parent = fresh_db.create_device(_payload("induk-lokal", "10.40.0.1"))
    child = fresh_db.create_device(_payload("anak-lokal", "10.40.0.2"))
    _user(fresh_db, "uplink-admin", "admin")
    csrf = _login(client, "uplink-admin")

    response = client.patch(
        f"/api/devices/{child}/uplink",
        json={"parent_id": parent},
        headers={"X-CSRF-Token": csrf},
    )
    assert response.status_code == 200, response.get_json()
    assert response.get_json()["device"]["parent_id"] == parent
    assert fresh_db.get_device(child)["parent_id"] == parent

    entries = fresh_db.list_audit_log(action="device.uplink")["entries"]
    assert entries[0]["summary"] == "Mengubah uplink anak-lokal menjadi induk-lokal"

    response = client.patch(
        f"/api/devices/{child}/uplink",
        json={"parent_id": None},
        headers={"X-CSRF-Token": csrf},
    )
    assert response.status_code == 200, response.get_json()
    assert response.get_json()["device"]["parent_id"] is None


def test_patch_uplink_rejects_self_cycle_missing_parent_and_missing_key(client, fresh_db):
    device = fresh_db.create_device(_payload("perangkat-uji", "10.40.1.1"))
    _user(fresh_db, "uplink-admin-2", "admin")
    csrf = _login(client, "uplink-admin-2")
    headers = {"X-CSRF-Token": csrf}

    response = client.patch(f"/api/devices/{device}/uplink", json={"parent_id": device}, headers=headers)
    assert response.status_code == 400
    assert response.get_json()["error"] == "Perangkat tidak boleh menjadi uplink dirinya sendiri."

    response = client.patch(f"/api/devices/{device}/uplink", json={"parent_id": 999999}, headers=headers)
    assert response.status_code == 400
    assert response.get_json()["error"] == "Perangkat uplink tidak ditemukan."

    response = client.patch(f"/api/devices/{device}/uplink", json={}, headers=headers)
    assert response.status_code == 400
    assert response.get_json()["error"] == "Uplink wajib diisi."


def test_patch_uplink_rejects_cycle(client, fresh_db):
    first = fresh_db.create_device(_payload("siklus-a", "10.40.2.1"))
    second = fresh_db.create_device(_payload("siklus-b", "10.40.2.2", parent_id=first))
    _user(fresh_db, "uplink-admin-3", "admin")
    csrf = _login(client, "uplink-admin-3")

    response = client.patch(
        f"/api/devices/{first}/uplink",
        json={"parent_id": second},
        headers={"X-CSRF-Token": csrf},
    )
    assert response.status_code == 400
    assert response.get_json()["error"] == "Uplink ini membuat siklus rantai uplink."
    assert fresh_db.get_device(first)["parent_id"] is None


def test_patch_uplink_permissions(client, fresh_db):
    parent = fresh_db.create_device(_payload("izin-induk", "10.40.3.1"))
    child = fresh_db.create_device(_payload("izin-anak", "10.40.3.2"))
    _user(fresh_db, "uplink-viewer", "viewer")
    _user(fresh_db, "uplink-operator", "operator")

    viewer_csrf = _login(client, "uplink-viewer")
    response = client.patch(
        f"/api/devices/{child}/uplink",
        json={"parent_id": parent},
        headers={"X-CSRF-Token": viewer_csrf},
    )
    assert response.status_code == 403
    assert response.get_json()["code"] == "forbidden"

    operator_csrf = _login(client, "uplink-operator")
    response = client.patch(
        f"/api/devices/{child}/uplink",
        json={"parent_id": parent},
        headers={"X-CSRF-Token": operator_csrf},
    )
    assert response.status_code == 200, response.get_json()

    response = client.patch(f"/api/devices/{child}/uplink", json={"parent_id": parent})
    assert response.status_code == 403
    assert response.get_json()["code"] == "csrf"


def test_topology_parent_name_survives_group_filter(client, fresh_db):
    group_a = fresh_db.create_group("Grup Dalam", "uji")
    group_b = fresh_db.create_group("Grup Luar", "uji")
    parent = fresh_db.create_device(_payload("induk-luar-grup", "10.40.4.1", group_id=group_b))
    child = fresh_db.create_device(
        _payload("anak-dalam-grup", "10.40.4.2", parent_id=parent, group_id=group_a)
    )
    _user(fresh_db, "uplink-admin-4", "admin")
    _login(client, "uplink-admin-4")

    body = client.get(f"/api/topology?group={group_a}").get_json()
    node = next(item for item in body["nodes"] if item["id"] == child)
    assert node["parent_name"] == "induk-luar-grup"
    assert body["edges"] == []
```

- [x] **Step 2: Jalankan tes untuk memastikan gagal**

Run: `.venv\Scripts\python.exe -m pytest tests/test_device_uplink.py -q`

Expected: FAIL karena `PATCH /api/devices/<id>/uplink` belum ada dan `parent_name` belum ada.

- [x] **Step 3: Implementasi helper validasi bersama**

Di `backend/routes/devices.py`, tambahkan sebelum `_validate_device`:

```python
def _validate_uplink(parent_id, device_id=None):
    """Validasi induk uplink: ada, bukan diri sendiri, dan tidak membentuk siklus."""
    if parent_id is None:
        return None
    if device_id is not None and parent_id == device_id:
        return "Perangkat tidak boleh menjadi uplink dirinya sendiri."
    parent = db.get_device(parent_id)
    if parent is None:
        return "Perangkat uplink tidak ditemukan."
    cursor_id = parent_id
    visited = set()
    while cursor_id is not None:
        if cursor_id in visited:
            return "Uplink ini membuat siklus rantai uplink."
        if device_id is not None and cursor_id == device_id:
            return "Uplink ini membuat siklus rantai uplink."
        visited.add(cursor_id)
        ancestor = db.get_device(cursor_id)
        cursor_id = (ancestor or {}).get("parent_id")
    return None
```

Ganti blok validasi `parent_id` di `_validate_device` dengan:

```python
    error = _validate_uplink(parent_id, existing_id)
    if error:
        return {}, error
```

- [x] **Step 4: Implementasi fungsi database dan route**

Di `backend/db/devices.py`, setelah `update_device`:

```python
def update_device_uplink(device_id, parent_id):
    """Simpan hanya relasi uplink, tanpa menyentuh kredensial atau field lain."""
    with transaction() as conn:
        cursor = conn.execute(
            "UPDATE devices SET parent_id = ?, updated_at = ? WHERE id = ?",
            (parent_id, _now(), device_id),
        )
        return cursor.rowcount > 0
```

Di `backend/routes/devices.py`, setelah `api_update_device`:

```python
@bp.patch("/api/devices/<int:device_id>/uplink")
@roles("admin", "operator")
def api_update_device_uplink(device_id):
    device = db.get_device(device_id)
    if device is None:
        return jsonify({"error": "Perangkat tidak ditemukan."}), 404
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or "parent_id" not in data:
        return jsonify({"error": "Uplink wajib diisi."}), 400
    parent_id, error = _parse_optional_id(data.get("parent_id"), "Uplink")
    if error:
        return jsonify({"error": error}), 400
    error = _validate_uplink(parent_id, device_id)
    if error:
        return jsonify({"error": error}), 400
    if parent_id == device.get("parent_id"):
        return jsonify({"device": device})
    parent_name = None
    if parent_id is not None:
        parent_name = db.get_device(parent_id)["name"]
    db.update_device_uplink(device_id, parent_id)
    audit(
        "device.uplink",
        f"device:{device_id}",
        f"Mengubah uplink {device['name']} menjadi {parent_name or 'tanpa uplink'}",
    )
    return jsonify({"device": db.get_device(device_id)})
```

Di `backend/db/devices.py`, ubah `topology_rows`:

```sql
SELECT d.id, d.name, d.ip, d.type, d.status, d.location, d.latency_ms,
       d.parent_id, p.name AS parent_name, d.group_id, g.name AS group_name
FROM devices d
LEFT JOIN devices p ON p.id = d.parent_id
LEFT JOIN host_groups g ON g.id = d.group_id
ORDER BY d.name COLLATE NOCASE
```

Di `backend/routes/devices.py`, tambahkan `"parent_name": r["parent_name"],` pada dict node `/api/topology`.

- [x] **Step 5: Jalankan tes backend**

Run: `.venv\Scripts\python.exe -m pytest tests/test_device_uplink.py tests/test_uplink_cycle.py -q`

Expected: PASS.

- [x] **Step 6: Perbarui route baseline**

Run: `.venv\Scripts\python.exe tools\route_map.py $env:TEMP\kopegtel-route-map.txt`

Tambahkan baris berikut ke `docs/route-map.baseline.txt` setelah `PUT /api/devices/<int:device_id>/thresholds`:

```text
PATCH /api/devices/<int:device_id>/uplink -> devices.api_update_device_uplink
```

Perbarui baris `# total: 153` menjadi `# total: 154`.

Verifikasi: `.venv\Scripts\python.exe tools\route_map.py $env:TEMP\kopegtel-route-map.txt` lalu bandingkan dengan baseline. Tidak ada selisih.

- [x] **Step 7: Commit**

```bash
git add backend/routes/devices.py backend/db/devices.py tests/test_device_uplink.py docs/route-map.baseline.txt
git commit -m "feat(topology): endpoint uplink dan nama induk"
```

---

### Task 2: Markup, Gaya, dan Render Kanvas Baru

**Files:**
- Modify: `monitoring.html:238-311` (panel Peta)
- Modify: `monitoring.html:12-13` (naikkan versi `dashboard.css` dan tambah `topology.css`)
- Modify: `monitoring.html:324` (naikkan versi `monitoring.js`)
- Create: `assets/css/topology.css`
- Modify: `assets/js/monitoring.js:344-603` (bagian Maps)
- Create: `tests/test_monitoring_markup.py`

**Interfaces:**
- Consumes: `GET /api/topology` (node dengan `parent_name`), `window.NMSFormat`, `window.apiFetch`, `window.NMSUi` (dari Task 1).
- Produces:
  - `const MAP_GHOST_ID = "__relasi__";`
  - `function visibleMapNodes(data) -> Array<node>`
  - `function layoutTopology(nodes, showGhost) -> {levels, children, byId, ghostId}`
  - `function renderTopology(data) -> void`
  - `function selectNode(id) -> void`
  - `function isUplinkDirty() -> boolean` (stub `false` di Task 2, diisi Task 3)
  - `function populateUplinkEditor(node) -> void` (stub menyembunyikan editor di Task 2, diisi Task 3)
  - `async function loadMaps({ silent = false } = {}) -> void`
  - Elemen dengan id: `map-subtitle`, `map-status`, `map-search`, `map-unlinked`, `map-unlinked-count`, `map-filter-reset`, `map-relate`, `map-state`, `map-state-text`, `map-state-action`, `map-note`, `map-detail-empty`, `map-detail-content`, `map-detail-uplink`, `map-uplink-field`, `map-uplink`, `map-uplink-save`, `map-uplink-status`, `map-legend-fiber`, `map-legend-unlinked`.

- [x] **Step 1: Tulis tes markup yang gagal**

Buat `tests/test_monitoring_markup.py`:

```python
"""Regression markup panel Peta: kontrol, keadaan, dan stylesheet wajib ada."""

import os
import re

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML_PATH = os.path.join(BASE_DIR, "monitoring.html")
CSS_PATH = os.path.join(BASE_DIR, "assets", "css", "topology.css")


def _html():
    with open(HTML_PATH, encoding="utf-8") as handle:
        return handle.read()


def test_map_redesign_controls_present():
    html = _html()
    for element_id in (
        "map-subtitle",
        "map-status",
        "map-search",
        "map-unlinked",
        "map-unlinked-count",
        "map-filter-reset",
        "map-relate",
        "map-state",
        "map-state-text",
        "map-state-action",
        "map-note",
        "map-detail-empty",
        "map-detail-content",
        "map-detail-uplink",
        "map-uplink-field",
        "map-uplink",
        "map-uplink-save",
        "map-uplink-status",
        "map-legend-fiber",
        "map-legend-unlinked",
    ):
        assert f'id="{element_id}"' in html, element_id


def test_map_ids_are_unique():
    ids = re.findall(r'id="([^"]+)"', _html())
    duplicates = {value for value in ids if ids.count(value) > 1}
    assert duplicates == set()


def test_map_inspector_is_always_rendered():
    assert 'id="map-detail" hidden' not in _html()


def test_map_uses_dedicated_stylesheet_after_dashboard():
    html = _html()
    dashboard = html.find("dashboard.css")
    topology = html.find("topology.css")
    assert dashboard > -1
    assert topology > dashboard
    assert os.path.isfile(CSS_PATH)


def test_no_em_dash_in_monitoring_markup():
    assert "—" not in _html()
```

- [x] **Step 2: Jalankan tes untuk memastikan gagal**

Run: `.venv\Scripts\python.exe -m pytest tests/test_monitoring_markup.py -q`

Expected: FAIL karena id baru dan `topology.css` belum ada.

- [x] **Step 3: Ganti markup panel Peta**

Ganti blok `<section class="view" data-view="maps" ...>` sampai `</section>` sebelum footer dengan struktur berikut. Pertahankan `id` lama yang masih dipakai (`map-title`, `map-group`, `map-truncation`, `map-detail`, `map-detail-title`, `map-detail-type`, `map-detail-ip`, `map-detail-status`, `map-detail-latency`, `map-detail-group`, `map-detail-location`, `map-fiber`, `map-fiber-list`, `map-detail-link`, `topology-svg`).

```html
<section class="view" data-view="maps" aria-labelledby="map-title" hidden>
  <section class="stats" aria-label="Ringkasan topologi">
    <!-- empat kartu statistik yang sudah ada, tidak berubah -->
  </section>

  <div class="map-layout">
    <section class="panel map-panel" aria-labelledby="map-title">
      <div class="panel__head map-panel__head">
        <div>
          <h2 class="panel__title" id="map-title">Peta topologi</h2>
          <p class="panel__sub" id="map-subtitle">Memuat ringkasan topologi...</p>
        </div>
        <button class="btn btn--ghost" id="map-relate" type="button" hidden>Atur relasi</button>
      </div>

      <div class="map-toolbar">
        <label class="field field--compact">
          <span class="sr-only">Filter grup</span>
          <select id="map-group"><option value="all">Semua grup</option></select>
        </label>
        <label class="field field--compact">
          <span class="sr-only">Filter status</span>
          <select id="map-status">
            <option value="all">Semua status</option>
            <option value="online">Tersambung</option>
            <option value="degraded">Degradasi</option>
            <option value="offline">Terputus</option>
            <option value="unknown">Tidak diketahui</option>
          </select>
        </label>
        <label class="field field--search field--compact">
          <span class="sr-only">Cari perangkat</span>
          <input id="map-search" type="search" placeholder="Cari nama atau IP" autocomplete="off" />
        </label>
        <button class="chip-toggle" id="map-unlinked" type="button" aria-pressed="false">
          Tanpa uplink <span class="chip-toggle__count" id="map-unlinked-count">0</span>
        </button>
        <button class="btn btn--ghost btn--compact" id="map-filter-reset" type="button" hidden>Hapus filter</button>
      </div>

      <p class="map-truncation" id="map-truncation" hidden role="status"></p>
      <div class="map-state" id="map-state" hidden>
        <p class="map-state__text" id="map-state-text" aria-live="polite"></p>
        <button class="btn btn--ghost" id="map-state-action" type="button" hidden></button>
      </div>
      <p class="map-note" id="map-note" hidden></p>
      <div class="map-scroll" id="map-scroll">
        <svg id="topology-svg" role="group" aria-label="Peta topologi jaringan" xmlns="http://www.w3.org/2000/svg"></svg>
      </div>

      <div class="map-legend" id="map-legend">
        <span><span class="legend-dot legend-dot--ok"></span>Tersambung</span>
        <span><span class="legend-dot legend-dot--warn"></span>Degradasi</span>
        <span><span class="legend-dot legend-dot--down"></span>Terputus</span>
        <span><span class="legend-dot legend-dot--idle"></span>Tidak diketahui</span>
        <span id="map-legend-fiber" hidden><span class="legend-line legend-line--fiber"></span>Link fiber (warna = status)</span>
        <span id="map-legend-unlinked" hidden><span class="legend-line"></span>Relasi belum diatur</span>
      </div>
    </section>

    <aside class="panel map-detail" aria-label="Detail perangkat" id="map-detail">
      <div class="map-detail__body">
        <div class="map-detail__empty" id="map-detail-empty">
          <p class="map-detail__empty-title">Pilih perangkat pada peta</p>
          <p class="map-detail__empty-text">Detail, uplink, dan link fiber muncul di sini.</p>
        </div>
        <div id="map-detail-content" hidden>
          <h2 class="map-detail__name" id="map-detail-title">-</h2>
          <p class="map-detail__type" id="map-detail-type">-</p>
          <dl class="detail-list">
            <div><dt>Alamat IP</dt><dd id="map-detail-ip">-</dd></div>
            <div><dt>Status</dt><dd id="map-detail-status">-</dd></div>
            <div><dt>Latensi</dt><dd id="map-detail-latency">-</dd></div>
            <div><dt>Grup</dt><dd id="map-detail-group">-</dd></div>
            <div><dt>Lokasi</dt><dd id="map-detail-location">-</dd></div>
            <div><dt>Uplink</dt><dd id="map-detail-uplink">-</dd></div>
          </dl>
          <div class="map-uplink" id="map-uplink-field" hidden>
            <label class="field" for="map-uplink">
              <span>Uplink (induk)</span>
              <select id="map-uplink"></select>
            </label>
            <p class="map-uplink__hint">Pilih perangkat induk, lalu simpan.</p>
            <div class="map-detail__actions">
              <button class="btn btn--primary" id="map-uplink-save" type="button" disabled>Simpan relasi</button>
            </div>
            <p class="map-uplink__status" id="map-uplink-status" aria-live="polite"></p>
          </div>
          <div class="map-fiber" id="map-fiber" hidden>
            <h3 class="detail-subhead">Link fiber</h3>
            <ul class="fiber-link-list" id="map-fiber-list"></ul>
          </div>
          <div class="map-detail__actions">
            <a class="btn btn--primary" id="map-detail-link" href="inventory.html#hosts">Lihat detail</a>
          </div>
        </div>
      </div>
    </aside>
  </div>
</section>
```

Di `<head>`, tambahkan setelah `dashboard.css`:

```html
<link rel="stylesheet" href="assets/css/topology.css?v=1" />
```

Naikkan `assets/css/dashboard.css?v=30` menjadi `?v=31` dan `assets/js/monitoring.js?v=6` menjadi `?v=7`.

- [x] **Step 4: Buat `assets/css/topology.css`**

Isi minimal dengan kelas berikut, memakai token yang ada:

- `.map-panel__head`, `.map-toolbar`, `.field--compact`, `.btn--compact`
- `.map-layout` dua kolom `minmax(0, 1.65fr) minmax(300px, 0.85fr)`; di bawah 1100px menjadi satu kolom.
- `.chip-toggle`, `.chip-toggle.is-active`, `.chip-toggle__count`, `.chip-toggle:focus-visible`
- `.map-state`, `.map-state__text`, `.map-note`
- `.map-detail__empty`, `.map-detail__empty-title`, `.map-detail__empty-text`
- `.map-uplink`, `.map-uplink__hint`, `.map-uplink__status`, `.map-uplink__status.is-pending`, `.map-uplink__status.is-error`
- `.map-node--ghost rect`, `.map-node--ghost .map-node__name`, `.map-node--ghost .map-node__meta`
- `.map-link--ghost`
- `.map-detail` selalu tampil.
- `.map-toolbar` memakai `display:flex; flex-wrap:wrap; gap:0.5rem; padding:0.85rem 1.15rem; border-top:1px solid var(--line);`
- `.chip-toggle` memakai border `var(--line-strong)`, latar `var(--surface-2)`, radius `var(--radius-pill)`, tinggi minimal 36px, dan `.is-active` memakai `color-mix` aksen 12% dengan border aksen.
- `.map-state` padding `2rem 1.15rem`, teks tengah, warna `var(--muted)`.
- `.map-node--ghost rect` `fill: var(--surface-2); stroke: var(--line-emphasis); stroke-dasharray: 5 5;`
- `.map-link--ghost` `stroke: var(--line-emphasis); stroke-dasharray: 4 5; animation: none;`
- Di `@media (max-width: 640px), (pointer: coarse)`, `.map-toolbar` menjadi kolom, kontrol mengisi lebar, `.chip-toggle` dan `.btn--compact` minimal 44px, dan `.map-node` tetap bisa digulir horizontal.

- [x] **Step 5: Tulis ulang bagian Maps di `monitoring.js`**

Ganti blok dari komentar `Maps: topologi dinamis` sampai sebelum `mapGroup.addEventListener` dengan implementasi berikut:

- State:
  - `let topologyData = null;`
  - `let selectedId = null;`
  - `const mapFilters = { status: "all", query: "", onlyUnlinked: false };`
  - `let mapStateAction = null;`
- `visibleMapNodes(data)` menyaring `data.nodes` dengan status, query pada `name` dan `ip` (lowercase), dan `onlyUnlinked` (`!node.parent_id`).
- `layoutTopology(nodes, showGhost)`:
  - Bangun `children` dan `roots` seperti sekarang.
  - Bila `showGhost`, buat node `{ id: MAP_GHOST_ID, name: "Relasi belum diatur", ip: "", type: "ghost", status: "ghost", parent_id: null }`, jadikan satu-satunya akar, dan pasang semua akar lama sebagai anak ghost.
  - Kembalikan `{ levels, children, byId, ghostId: showGhost ? MAP_GHOST_ID : null }`.
- `renderTopology(data)`:
  - Simpan `topologyData = data`.
  - Hitung `nodes = data.nodes || []`, `fiberCount = (data.fiber_links || []).length`.
  - Perbarui stats seperti sekarang.
  - Perbarui `mapSubtitle`: `Memuat...` tidak dipakai di sini; teks normal `${data.total} perangkat · ${uplinkCount} punya uplink · ${fiberCount} link fiber`.
  - `mapLegendFiber.hidden = fiberCount === 0`.
  - Tentukan `showGhost = nodes.length > 0 && nodes.every((node) => !node.parent_id)`.
  - Tentukan `uplinkOutside = !showGhost && nodes.length > 0 && (data.edges || []).length === 0 && nodes.some((node) => node.parent_id)`.
  - `mapLegendUnlinked.hidden = !showGhost`.
  - `mapNote`:
    - bila `showGhost`: `"Relasi belum diatur. 0 dari " + nodes.length + " perangkat punya uplink."` dan tampil.
    - bila `uplinkOutside`: `"Uplink berada di luar tampilan saat ini."` dan tampil.
    - selain itu sembunyikan.
  - Bila `nodes.length === 0`:
    - bila `data.group != null`: state "Grup ini belum punya perangkat." dengan aksi "Tampilkan semua grup" yang mengubah `mapGroup.value = "all"` lalu `loadMaps()`.
    - selain itu: state "Belum ada perangkat pada topologi." dengan aksi "Buka Inventaris" yang mengarah ke `inventory.html#hosts`.
    - hentikan render.
  - `const visible = visibleMapNodes(data)`.
  - Bila `visible.length === 0`: state "Tidak ada perangkat yang cocok dengan filter." dengan aksi "Hapus filter" yang memanggil `resetClientFilters()`. Hentikan render.
  - Sembunyikan state, tampilkan `map-scroll`.
  - Render SVG:
    - `const { levels, byId, ghostId } = layoutTopology(visible, showGhost);`
    - Hitung `width`, `height`, dan posisi seperti sekarang.
    - Gambar garis ghost ke setiap akar dengan `class="map-link map-link--ghost"`.
    - Gambar edge parent-child seperti sekarang.
    - Gambar fiber seperti sekarang, lalu node.
    - Node ghost digambar sebagai `<g class="map-node map-node--ghost" aria-hidden="true">` dengan rect, teks nama, dan teks meta. Tidak punya `tabindex`, `role`, atau event klik.
    - Node biasa tetap `tabindex="0"`, `role="button"`, `aria-label`, klik, dan keydown Enter/Space.
  - Setelah render, bila `selectedId` ada di `visible`, panggil `selectNode(selectedId)`. Bila tidak, kosongkan inspector dengan `clearSelection()`.
- `selectNode(id)`:
  - Cari node di `topologyData.nodes`; bila tidak ada, `clearSelection()`.
  - Toggle `.is-selected` pada node SVG.
  - `mapDetailEmpty.hidden = true; mapDetailContent.hidden = false;`
  - Isi field yang sudah ada.
  - `mapDetailUplink.textContent = node.parent_id ? (node.parent_name || \`Perangkat #${node.parent_id}\`) : "Tanpa uplink";`
  - Panggil `populateUplinkEditor(node)` (fungsi ini boleh berupa stub kosong di Task 2; Task 3 mengisinya).
- `clearSelection()`:
  - `selectedId = null`, hapus `.is-selected`, `mapDetailEmpty.hidden = false`, `mapDetailContent.hidden = true`.
- `resetClientFilters()`:
  - `mapFilters.status = "all"; mapFilters.query = ""; mapFilters.onlyUnlinked = false;`
  - Set `mapStatus.value = "all"`, `mapSearch.value = ""`, `mapUnlinked.setAttribute("aria-pressed", "false")`, `mapUnlinked.classList.remove("is-active")`.
  - `renderTopology(topologyData)`.
- `updateMapChrome()`:
  - `mapUnlinkedCount.textContent = String((topologyData.nodes || []).filter((node) => !node.parent_id).length)`
  - `mapUnlinked.classList.toggle("is-active", mapFilters.onlyUnlinked)`
  - `mapUnlinked.setAttribute("aria-pressed", String(mapFilters.onlyUnlinked))`
  - `mapFilterReset.hidden = !(mapFilters.status !== "all" || mapFilters.query || mapFilters.onlyUnlinked)`
  - `mapRelate.hidden = true` (Task 3 mengubahnya menjadi role-aware)
- `function isUplinkDirty() { return false; }` dan `function populateUplinkEditor() { mapUplinkField.hidden = true; }` sebagai stub Task 2. Task 3 menggantinya.
- `function showMapState(text, actionLabel, handler)`:
  - Isi `mapStateText.textContent`, atur `mapStateAction.hidden`, `mapStateAction.textContent`, dan `mapStateAction.onclick = handler`.
  - `mapState.hidden = false; mapScroll.hidden = true;`
- `hideMapState()`: `mapState.hidden = true; mapScroll.hidden = false;`
- `loadMaps({ silent = false } = {})`:
  - Bila `silent && isUplinkDirty()` return.
  - Bila tidak silent dan `topologyData` null, `showMapState("Memuat topologi...", "", null)`.
  - Ambil `/api/topology` dengan parameter grup seperti sekarang.
  - Sukses: `renderTopology(data); updateMapChrome();`
  - Gagal: `clearSelection(); mapSubtitle.textContent = "Data topologi tidak tersedia."; showMapState(\`Gagal memuat topologi: ${error.message}\`, "Coba lagi", () => loadMaps());`
- Event:
  - `mapGroup change` -> `loadMaps()`
  - `mapStatus change` -> set filter, `updateMapChrome()`, `renderTopology(topologyData)`
  - `mapSearch input` debounce 200ms -> set filter, `updateMapChrome()`, `renderTopology(topologyData)`
  - `mapUnlinked click` -> toggle, `updateMapChrome()`, `renderTopology(topologyData)`
  - `mapFilterReset click` -> `resetClientFilters()`
- Boot: ganti pemanggilan `loadMaps` di auto-refresh menjadi `loadMaps({ silent: true })`. Pemanggilan awal tetap `loadMaps()`.

- [x] **Step 6: Jalankan tes markup**

Run: `.venv\Scripts\python.exe -m pytest tests/test_monitoring_markup.py -q`

Expected: PASS.

- [x] **Step 7: Uji manual read-only**

Start server uji terpisah dengan database sementara dan seed perangkat nyata. Checklist:

- Panel menampilkan 4 kartu statistik.
- Subjudul menampilkan jumlah perangkat, punya uplink, dan link fiber.
- Kanvas menampilkan kartu "Relasi belum diatur" dan garis putus-putus ke semua akar.
- Inspector selalu tampil dan menampilkan keadaan "Pilih perangkat pada peta".
- Klik node membuka detail dan menandai node.
- Filter status, pencarian, dan toggle "Tanpa uplink" menyaring kanvas.
- Filter tanpa hasil menampilkan aksi "Hapus filter" yang bekerja.
- Tidak ada error konsol.

- [x] **Step 8: Commit**

```bash
git add monitoring.html assets/css/topology.css assets/js/monitoring.js tests/test_monitoring_markup.py
git commit -m "feat(topology): kanvas operasional dan inspector"
```

---

### Task 3: Editor Uplink di Inspector

**Files:**
- Modify: `assets/js/monitoring.js` (bagian Maps, fungsi `populateUplinkEditor`, `startRelateFlow`, `saveUplink`)
- Modify: `tests/test_monitoring_markup.py` (tambahkan assertion untuk `map-uplink-save` sudah ada)

**Interfaces:**
- Consumes: `PATCH /api/devices/<id>/uplink` dari Task 1, `canEditTopology()`, `mapFilters`, `loadMaps`.
- Produces:
  - `function canEditTopology() -> boolean`
  - `function descendantIds(nodes, rootId) -> Set<number>`
  - `function populateUplinkEditor(node) -> void`
  - `function updateUplinkDirty() -> void`
  - `function startRelateFlow() -> void`
  - `async function saveUplink() -> void`

- [x] **Step 1: Tulis tes markup tambahan**

Tambahkan ke `tests/test_monitoring_markup.py`:

```python
def test_map_uplink_editor_is_present_but_starts_hidden():
    html = _html()
    assert 'id="map-uplink-field" hidden' in html
    assert 'id="map-uplink-save" type="button" disabled' in html
```

Run: `.venv\Scripts\python.exe -m pytest tests/test_monitoring_markup.py -q`

Expected: PASS setelah markup Task 2.

- [x] **Step 2: Implementasi role dan editor**

Di `monitoring.js`:

```js
function canEditTopology() {
  const role = (window.__nmsMe || {}).role;
  return role === "admin" || role === "operator";
}
```

`descendantIds(nodes, rootId)`:

- Bangun `children` dari `parent_id` pada seluruh `topologyData.nodes`.
- Telusuri DFS dari `rootId`, kumpulkan semua id anak dan cucu.
- Kembalikan `Set`.

`populateUplinkEditor(node)`:

- Bila `!canEditTopology()`, `mapUplinkField.hidden = true`, `mapUplink.innerHTML = ""`, dan hentikan.
- `mapUplinkField.hidden = false`.
- Opsi pertama `<option value="">Tanpa uplink</option>`.
- Untuk setiap node di `topologyData.nodes`, lewati `node` itu sendiri dan id di `descendantIds`.
- Label opsi: `node.name + " · " + node.ip`.
- Bila `node.parent_id` ada dan tidak ada di opsi, tambahkan `<option value="${id}">${node.parent_name || "Perangkat #" + id}${node.parent_name ? " (di luar tampilan)" : " (tidak ditemukan)"}</option>`.
- Set `mapUplink.value = node.parent_id == null ? "" : String(node.parent_id)`.
- `mapUplinkSave.disabled = true; mapUplinkSave.textContent = "Simpan relasi";`
- `mapUplinkStatus.textContent = "";`
- `mapUplink.dataset.original = mapUplink.value;`

`updateUplinkDirty()`:

- `const dirty = mapUplink.value !== (mapUplink.dataset.original || "");`
- `mapUplinkSave.disabled = !dirty;`
- `mapUplinkStatus.textContent = dirty ? "Belum disimpan." : "";`
- `mapUplinkStatus.classList.toggle("is-pending", dirty);`

`isUplinkDirty()`:

- Ganti stub Task 2 dengan `return !mapUplinkField.hidden && mapUplinkSave && !mapUplinkSave.disabled;`

`updateMapChrome()`:

- Tambahkan `mapRelate.hidden = !canEditTopology() || !(topologyData.nodes || []).length;` di akhir fungsi.

`startRelateFlow()`:

- Bila tidak ada node, return.
- Bila `visibleMapNodes(topologyData).length === 0`, `resetClientFilters()`.
- Pilih node pertama yang `!node.parent_id`, jika tidak ada pilih node pertama.
- `selectNode(id)`, lalu `mapUplink.focus()`.

`saveUplink()`:

- Bila `!canEditTopology()` atau tidak ada `selectedId`, return.
- `const parentId = mapUplink.value ? Number(mapUplink.value) : null;`
- Bila sama dengan nilai awal, return.
- Nonaktifkan tombol, teks "Menyimpan...", status "Menyimpan relasi...".
- `await window.apiFetch(\`/api/devices/${selectedId}/uplink\`, { method: "PATCH", body: { parent_id: parentId } });`
- Sukses:
  - `window.NMSUi.toast("Relasi disimpan.");`
  - Bila `mapFilters.onlyUnlinked`, matikan toggle supaya node tetap terlihat.
  - `await loadMaps({ silent: true });`
  - `selectNode(selectedId);`
  - `mapUplinkStatus.textContent = "Tersimpan.";`
  - `mapUplinkSave.textContent = "Simpan relasi";`
- Gagal:
  - `mapUplinkStatus.textContent = error.message;`
  - `mapUplinkStatus.classList.add("is-error");`
  - `mapUplinkSave.disabled = false;`
  - `mapUplinkSave.textContent = "Simpan relasi";`
- Akhirnya hapus kelas `is-error` saat input berubah.

- [x] **Step 3: Pasang event**

- `mapUplink change` -> `updateUplinkDirty()`
- `mapUplinkSave click` -> `saveUplink()`
- `mapRelate click` -> `startRelateFlow()`
- Di `loadMaps`, bila `silent && isUplinkDirty()`, return.

- [x] **Step 4: Uji manual editor**

Checklist:

- Login admin/operator: tombol "Atur relasi" tampil, pilihan uplink tampil saat node dipilih.
- Tombol "Simpan relasi" nonaktif sebelum pilihan berubah.
- Pilih induk, tombol aktif, status "Belum disimpan.".
- Simpan: toast "Relasi disimpan.", garis baru muncul, node tetap terpilih.
- Pilih "Tanpa uplink" lalu simpan: garis hilang, inspector menampilkan "Tanpa uplink".
- Pilih diri sendiri atau turunan tidak tersedia di opsi.
- Muat ulang otomatis 15 detik tidak menghapus pilihan yang belum disimpan.
- Login viewer: tidak ada tombol "Atur relasi", tidak ada pilihan uplink, hanya teks uplink.
- Panggil endpoint langsung sebagai viewer: 403.

- [x] **Step 5: Commit**

```bash
git add assets/js/monitoring.js tests/test_monitoring_markup.py
git commit -m "feat(topology): editor uplink di inspector"
```

---

### Task 4: Verifikasi Penuh dan Baseline

**Files:**
- Tidak ada file baru.
- Verifikasi: seluruh tes, route baseline, browser desktop/mobile/tema.

- [x] **Step 1: Jalankan seluruh tes**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`

Expected: PASS, tidak ada kegagalan.

- [x] **Step 2: Verifikasi route baseline**

Run:

```powershell
.venv\Scripts\python.exe tools\route_map.py $env:TEMP\kopegtel-route-map.txt
Compare-Object (Get-Content $env:TEMP\kopegtel-route-map.txt) (Get-Content docs\route-map.baseline.txt)
```

Expected: tidak ada output dari `Compare-Object`.

- [x] **Step 3: Uji browser desktop**

Checklist:

- Halaman Pemantauan > Peta.
- Keadaan data saat ini: 3 perangkat, 0 relasi, 0 link fiber.
- Kartu ghost dan catatan tampil.
- Legend link fiber tersembunyi.
- Inspector kosong tampil.
- Pilih node, detail tampil.
- Filter grup, status, pencarian, toggle tanpa uplink.
- Simpan relasi antar dua perangkat uji.
- Keyboard: Tab ke node, Enter membuka inspector, Tab ke pilihan uplink, Space/Enter mengubah pilihan.
- Tidak ada error konsol.

- [x] **Step 4: Uji browser mobile dan tema**

Checklist:

- Lebar 390px: toolbar membungkus, inspector turun ke bawah, halaman tidak melebar.
- Target sentuh tombol dan pilihan minimal 44px.
- Tema terang dan gelap: teks, border, status, dan garis tetap terbaca.
- `prefers-reduced-motion`: garis tidak beranimasi.

- [ ] **Step 5: Commit akhir**

```bash
git add -A
git commit -m "feat(topology): rombak peta kanvas operasional"
```

Jika tidak ada perubahan tersisa, lewati commit ini.

> Catatan: commit akhir `git add -A` tidak dipakai karena working tree berisi perubahan lain yang tidak terkait. Pekerjaan topologi sudah masuk ke commit `d1eeb19` dan `b454cf3`.
