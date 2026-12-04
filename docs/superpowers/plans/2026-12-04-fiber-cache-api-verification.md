# Cache & API Prediksi Fiber Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Memastikan cache metrik prediksi dan endpoint ringkasan/detail fiber mengembalikan prediksi per ujung, dengan `/api/optical/summary` selalu memberi top-5 link berisiko.

**Architecture:** Perilaku utama sudah ada di `backend/fiber.py` dan `backend/routes/fiber.py`. Pekerjaan ini menambahkan tes karakterisasi, fallback untuk cache lama yang belum punya field prediksi, dan merapikan summary agar setiap link dievaluasi sekali.

**Tech Stack:** Python 3, Flask, SQLite, pytest.

**Spec:** `docs/superpowers/specs/2026-11-24-pilot-fiber-prediction-design.md` §8.2.4

## Global Constraints

- Data sintetis hanya di `tests/`; jangan menambah data demo ke runtime.
- Jangan menyentuh perubahan user yang belum di-commit.
- Jalankan tes dengan `.\.venv\Scripts\python.exe`.
- Pertahankan nama field yang sudah dipakai UI: `links_at_risk`, `at_risk_links`, `link_id`, `name`, `side`, `rx_dbm`, `threshold_dbm`, `slope_db_per_week`, `target`, `days`, `device_name`, `port`.
- Cache lama tanpa field `predicted_*` harus memicu evaluasi live, bukan menyembunyikan link berisiko.

## Review Focus

- Cache lama tanpa `predicted_*` tidak boleh menyembunyikan link berisiko.
- Ringkasan dengan lebih dari 5 prediksi harus memotong ke 5 dan urut ETA menaik.
- Detail link harus mengekspos prediksi A dan B, bukan hanya field top-level.
- Link tanpa prediksi tidak boleh muncul di `at_risk_links`.
- `links_at_risk` harus konsisten dengan jumlah entri prediksi yang dikumpulkan.

---

### Task 1: Fallback cache lama tanpa field prediksi

**Files:**
- Modify: `backend/fiber.py:27-38,186-200`
- Test: `tests/test_fiber_predict_api.py`

**Interfaces:**
- Consumes: `LINK_STATE_METRICS_KEYS`, `db.get_link_state`, `evaluate_link`
- Produces: `PREDICTION_METRIC_KEYS: tuple[str, ...]`; `cached_or_live_metrics(link)` hanya memakai cache bila semua field prediksi ada.

- [ ] **Step 1: Write the failing test**

```python
def test_optical_summary_recomputes_when_cache_lacks_prediction_fields(client, fresh_db):
    _mk_admin(fresh_db)
    _login(client)
    device_id = fresh_db.create_device(_DEVICE)
    link_id = _seed_link(fresh_db, device_id, name="Link Cache Lama")
    _hourly_trend(fresh_db, device_id, "sfp-sfpplus1", -14.2, -14.8)
    fresh_db.rollup_optical_hourly()
    fresh_db.save_link_state(
        link_id,
        consec={},
        status="ok",
        metrics={"rx_a_dbm": -14.6},
        ts=fresh_db._now(),
    )

    response = client.get("/api/optical/summary")
    assert response.status_code == 200, response.get_json()
    summary = response.get_json()
    assert summary["links_at_risk"] == 1, summary
    assert summary["at_risk_links"][0]["link_id"] == link_id
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_fiber_predict_api.py::test_optical_summary_recomputes_when_cache_lacks_prediction_fields -q -p no:cacheprovider`
Expected: FAIL karena `links_at_risk` bernilai 0.

- [ ] **Step 3: Implement fallback**

Di `backend/fiber.py`, setelah `LINK_STATE_METRICS_KEYS`:

```python
PREDICTION_METRIC_KEYS = tuple(
    key for key in LINK_STATE_METRICS_KEYS if key.startswith("predicted_")
)
```

Di `cached_or_live_metrics`, ubah syarat return cache menjadi:

```python
if state.get("status") and all(key in metrics for key in PREDICTION_METRIC_KEYS):
    return state["status"], metrics
```

- [ ] **Step 4: Run test to verify it passes**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_fiber_predict_api.py::test_optical_summary_recomputes_when_cache_lacks_prediction_fields -q -p no:cacheprovider`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/fiber.py tests/test_fiber_predict_api.py
git commit -m "fix(fiber): fallback cache tanpa field prediksi"
```

### Task 2: Kontrak top-5 ringkasan

**Files:**
- Modify: `backend/routes/fiber.py:58-104`
- Test: `tests/test_fiber_predict_api.py`

**Interfaces:**
- Consumes: `fiber_calc.cached_or_live_metrics(link)`, `db.list_fiber_links()`
- Produces: `links_at_risk: int` (jumlah entri prediksi), `at_risk_links: list[dict]` (maks 5, urut `days` menaik).

- [ ] **Step 1: Tambahkan helper cache prediksi lengkap**

Helper menulis semua field `predicted_*` (nilai `None` untuk ujung yang tidak berisiko) agar cache dianggap lengkap oleh Task 1.

```python
def _cached_prediction(db_module, link_id, *, side="a", days=4.0, target="warn",
                       threshold=-15.0, slope=-0.5, rx=-14.6, status="ok"):
    metrics = {
        f"predicted_{field}_{s}": None
        for s in ("a", "b")
        for field in ("days", "target", "threshold", "slope")
    }
    metrics[f"rx_{side}_dbm"] = rx
    metrics[f"predicted_days_{side}"] = days
    metrics[f"predicted_target_{side}"] = target
    metrics[f"predicted_threshold_{side}"] = threshold
    metrics[f"predicted_slope_{side}"] = slope
    db_module.save_link_state(
        link_id, consec={}, status=status, metrics=metrics, ts=db_module._now()
    )
```

- [ ] **Step 2: Tulis tes top-5 dan perbarui tes ringkasan lama**

```python
def test_optical_summary_returns_top_five_at_risk_sorted_by_days(client, fresh_db):
    _mk_admin(fresh_db)
    _login(client)
    device_id = fresh_db.create_device(_DEVICE)
    link_ids = []
    for i in range(6):
        link_id = _seed_link(fresh_db, device_id, name=f"Link Risiko {i}")
        _cached_prediction(fresh_db, link_id, days=float(10 - i))
        link_ids.append(link_id)

    response = client.get("/api/optical/summary")
    assert response.status_code == 200, response.get_json()
    summary = response.get_json()

    assert summary["links_at_risk"] == 6
    assert len(summary["at_risk_links"]) == 5
    assert [item["days"] for item in summary["at_risk_links"]] == [5.0, 6.0, 7.0, 8.0, 9.0]
    assert [item["link_id"] for item in summary["at_risk_links"]] == [
        link_ids[5], link_ids[4], link_ids[3], link_ids[2], link_ids[1],
    ]
    first = summary["at_risk_links"][0]
    assert first["name"] == "Link Risiko 5"
    assert first["side"] == "A"
    assert first["rx_dbm"] == pytest.approx(-14.6)
    assert first["threshold_dbm"] == pytest.approx(-15.0)
    assert first["slope_db_per_week"] == pytest.approx(-0.5)
    assert first["target"] == "warn"
    assert first["device_name"] == "Uji Prediksi API"
    assert first["port"] == "sfp-sfpplus1"
```

Pada `test_optical_summary_exposes_at_risk_links`, ganti blok `fresh_db.save_link_state(...)` dengan:

```python
_cached_prediction(fresh_db, link_id, days=4.0)
```

- [ ] **Step 3: Jalankan tes**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_fiber_predict_api.py -q -p no:cacheprovider`
Expected: PASS (perilaku top-5 sudah ada; tes ini mengunci kontraknya).

- [ ] **Step 4: Rapikan summary agar satu kali evaluasi per link**

Di `backend/routes/fiber.py`, gabungkan dua loop `db.list_fiber_links()` menjadi satu loop. Di dalam loop, hitung `status, metrics` sekali, lalu isi `problem_links` dan `at_risk`. Sorting dan pemotongan tetap sama.

- [ ] **Step 5: Jalankan tes lagi**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_fiber_predict_api.py -q -p no:cacheprovider`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add backend/routes/fiber.py tests/test_fiber_predict_api.py
git commit -m "test(fiber): kunci kontrak top-5 ringkasan prediksi"
```

### Task 3: Prediksi per ujung di detail link

**Files:**
- Test: `tests/test_fiber_predict_api.py`

**Interfaces:**
- Consumes: `GET /api/fiber-links/<id>`, `evaluation.predictions`, field top-level `predicted_*`
- Produces: bukti bahwa ujung A dan B masing-masing punya prediksi.

- [ ] **Step 1: Tambahkan helper data hourly dan dukungan ujung B**

Tambahkan `from datetime import datetime, timedelta, timezone` dan helper:

```python
def _hourly_trend(db_module, device_id, port, start_rx, end_rx, *,
                  hours=72, end_hours_ago=25):
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    span = hours - 1
    for i in range(hours):
        ts = now - timedelta(hours=end_hours_ago + span - i)
        rx = start_rx + (end_rx - start_rx) * (i / span)
        db_module.record_optical_readings(
            device_id,
            ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
            [{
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
            }],
        )
```

Perluas `_seed_link` dengan parameter keyword `name="Link Prediksi API"`, `device_b_id=None`, `port_b=None`; gunakan `name` untuk nama link dan `f"Profil {name}"` untuk nama profil.

- [ ] **Step 2: Tulis tes detail**

```python
def test_fiber_link_detail_exposes_predictions_for_both_sides(client, fresh_db):
    _mk_admin(fresh_db)
    _login(client)
    device_a = fresh_db.create_device(_DEVICE)
    device_b = fresh_db.create_device(
        {**_DEVICE, "name": "Uji Prediksi API B", "ip": "10.0.0.3"}
    )
    link_id = _seed_link(
        fresh_db, device_a, name="Link Prediksi Dua Ujung",
        device_b_id=device_b, port_b="sfp-sfpplus2",
    )
    _hourly_trend(fresh_db, device_a, "sfp-sfpplus1", -14.2, -14.8)
    _hourly_trend(fresh_db, device_b, "sfp-sfpplus2", -14.3, -14.9)
    fresh_db.rollup_optical_hourly()

    response = client.get(f"/api/fiber-links/{link_id}")
    assert response.status_code == 200, response.get_json()
    evaluation = response.get_json()["evaluation"]
    assert set(evaluation["predictions"]) == {"a", "b"}

    for side in ("a", "b"):
        pred = evaluation["predictions"][side]
        assert pred is not None, side
        assert pred["target"] == "warn"
        assert pred["threshold_dbm"] == pytest.approx(-15.0)
        assert pred["days"] > 0
        assert pred["slope_db_per_week"] < 0
        assert evaluation[f"predicted_days_{side}"] == pytest.approx(pred["days"])
        assert evaluation[f"predicted_target_{side}"] == pred["target"]
        assert evaluation[f"predicted_threshold_{side}"] == pytest.approx(pred["threshold_dbm"])
        assert evaluation[f"predicted_slope_{side}"] == pytest.approx(pred["slope_db_per_week"])
```

- [ ] **Step 3: Jalankan tes**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_fiber_predict_api.py::test_fiber_link_detail_exposes_predictions_for_both_sides -q -p no:cacheprovider`
Expected: PASS

- [ ] **Step 4: Commit**

```bash
git add tests/test_fiber_predict_api.py
git commit -m "test(fiber): verifikasi prediksi per ujung di detail link"
```

### Task 4: Cache metrik prediksi dari poller

**Files:**
- Test: `tests/test_fiber_poller.py`

**Interfaces:**
- Consumes: `poller._evaluate_fiber_links()`, `db.get_link_state(link_id)`
- Produces: bukti bahwa `optical_link_state.metrics` menyimpan field `predicted_*`.

- [ ] **Step 1: Tulis tes cache**

Tambahkan `import json` lalu:

```python
def test_poller_caches_prediction_metrics(fresh_db):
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
```

- [ ] **Step 2: Jalankan tes**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_fiber_poller.py::test_poller_caches_prediction_metrics -q -p no:cacheprovider`
Expected: PASS

- [ ] **Step 3: Commit**

```bash
git add tests/test_fiber_poller.py
git commit -m "test(fiber): verifikasi cache metrik prediksi poller"
```

### Task 5: Verifikasi penuh

**Files:**
- Test: seluruh suite

- [ ] **Step 1: Jalankan suite fokus**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_fiber_predict_api.py tests/test_fiber_poller.py tests/test_fiber_predict.py tests/test_fiber_prediction_log.py tests/test_fiber.py -q -p no:cacheprovider`
Expected: PASS

- [ ] **Step 2: Jalankan suite penuh**

Run: `.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider -n auto`
Expected: PASS, tanpa warning baru selain `DeprecationWarning` Flask `__version__` yang sudah ada.

- [ ] **Step 3: Periksa diff**

Run: `git diff --stat` dan `git diff -- backend/fiber.py backend/routes/fiber.py tests/test_fiber_predict_api.py tests/test_fiber_poller.py`
Expected: hanya file terkait tugas yang berubah; perubahan user lain tidak tersentuh.

- [ ] **Step 4: Commit final bila ada perubahan tersisa**

```bash
git add docs/superpowers/plans/2026-12-04-fiber-cache-api-verification.md backend/fiber.py backend/routes/fiber.py tests/test_fiber_predict_api.py tests/test_fiber_poller.py
git commit -m "test(fiber): verifikasi cache dan API prediksi top-5"
```
