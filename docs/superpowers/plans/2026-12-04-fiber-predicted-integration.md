# Integrasi `fiber_predicted` — Severity, Dedupe, Close Margin Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Mengunci perilaku integrasi `fiber_predicted` di `evaluate_link`/poller: severity sesuai skala proyek, dedupe tanpa alert ulang, close margin anti-flapping, dan penutupan problem per perangkat saat hanya satu ujung pulih.

**Architecture:** Implementasi produksi sudah ada di commit `858d063` (`link_eval.predict_crossing`, issue `fiber_predicted`, `FIBER_PROBLEM_KINDS`, `_FIBER_EVAL_KINDS`, `open_problem`). Pekerjaan ini menambah tes regresi yang mengunci spesifikasi; satu perubahan produksi di `poller._evaluate_one_link` diperlukan karena problem sisi A/B saat ini hanya ditutup ketika seluruh kind hilang, bukan ketika perangkat sisi itu pulih.

**Tech Stack:** Python 3.11+, Flask, SQLite, pytest.

**Spec:** `docs/superpowers/specs/2026-11-24-pilot-fiber-prediction-design.md` §8.2.1–8.2.2

**Roadmap:** `docs/superpowers/plans/2026-11-24-roadmap-22-desember.md` baris 2 Des 2026.

## Global Constraints

- Severity mengikuti skala proyek: `average` (rank 3) > `warning` (rank 2).
  - target `crit`: ETA ≤ 7 hari → `high`; ETA > 7 hari → `average`.
  - target `warn`: ETA ≤ 7 hari → `average`; ETA > 7 hari → `warning`.
- Close margin hanya aktif bila `fiber_predicted` sudah terbuka (`was_bad`); horizon efektif = `fiber_predict_horizon_days + fiber_predict_close_margin_days`.
- Dedupe problem memakai kunci `(device_id, kind, link_id)` di `db.open_problem`; pembaruan pesan/severity tidak boleh mengirim alert ulang (`is_new=False`).
- Problem `fiber_predicted` teratribusi ke perangkat ujung A/B lewat `device_side`; saat satu ujung pulih, problem perangkat itu harus ditutup tanpa menutup ujung lain yang masih berisiko.
- Jangan menyentuh perubahan user yang belum di-commit di file lain.
- Jalankan tes dengan `.\.venv\Scripts\python.exe -m pytest ...`.

## Review Focus

- ETA ≤ 7 hari ke ambang waspada = `average`; ETA > 7 hari = `warning`; target kritis dekat = `high`.
- Dua evaluasi berulang tidak membuat problem `fiber_predicted` kedua dan tidak memicu alert kedua.
- ETA yang berayun di batas horizon tetap menghasilkan issue selama problem terbuka; issue baru hilang setelah ETA melewati horizon + margin.
- Dua ujung pada perangkat berbeda membuka dua problem; saat ujung B pulih, hanya problem B yang resolved.
- Tes memakai data nyata di DB tes dan fungsi produksi, bukan mock `evaluate_link`.

---

### Task 1: Tes per-ujung yang gagal (RED)

**Files:**
- Modify: `tests/test_fiber_poller.py`

**Interfaces:**
- Consumes: `fresh_db.create_device(payload) -> int`, `fresh_db.create_fiber_link(data) -> int`, `poller._evaluate_fiber_links()`, `fresh_db.list_problems(status, limit)`.
- Produces: tes regresi yang gagal karena problem ujung B tidak ditutup saat ujung B pulih.

- [x] **Step 1: Tambahkan parameter ujung B ke helper `_seed_link`**

Ubah signature dan payload:

```python
def _seed_link(db_module, device_id, name="Link Uji", length_km=10.0, *,
               device_b_id=None, port_b=None):
    ...
    return db_module.create_fiber_link(
        {
            ...
            "device_b_id": device_b_id,
            "port_b": port_b,
            ...
        }
    )
```

- [x] **Step 2: Tambahkan tes dua ujung**

```python
def test_poller_resolves_predicted_problem_per_recovered_side(fresh_db):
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
```

- [x] **Step 3: Jalankan tes dan pastikan gagal karena perilaku, bukan error**

Run:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_fiber_poller.py::test_poller_resolves_predicted_problem_per_recovered_side -q -p no:cacheprovider
```

Expected: FAIL pada assertion `still_open`/`resolved` karena problem ujung B masih terbuka. Jika error setup, perbaiki helper lebih dulu.

### Task 2: Tutup problem per perangkat (GREEN)

**Files:**
- Modify: `backend/poller.py` (`_evaluate_one_link`)

**Interfaces:**
- Consumes: `_issue_device_id(link, issue) -> int`, `db.resolve_problem(device_id, kind, link_id=None) -> int`.
- Produces: penutupan problem untuk perangkat yang tidak lagi punya issue pada kind tersebut, tanpa mengubah perilaku saat seluruh kind hilang.

- [x] **Step 1: Tambahkan cabang `else` setelah `elif not bad`**

```python
        elif not bad:
            fiber_calc.resolve_link_problems(link["id"], kind)
        else:
            # Kind masih bermasalah di perangkat lain; tutup problem
            # perangkat yang ujungnya sudah pulih.
            bad_devices = {
                _issue_device_id(link, issue) for issue in bad_issues
            }
            for device_id in (link.get("device_a_id"), link.get("device_b_id")):
                if device_id and device_id not in bad_devices:
                    db.resolve_problem(device_id, kind, link_id=link["id"])
```

- [x] **Step 2: Jalankan tes per-ujung**

Run:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_fiber_poller.py::test_poller_resolves_predicted_problem_per_recovered_side -q -p no:cacheprovider
```

Expected: `1 passed`.

- [x] **Step 3: Jalankan seluruh tes poller fiber**

Run:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_fiber_poller.py -q -p no:cacheprovider
```

Expected: semua PASS.

### Task 3: Tes karakterisasi severity dan close margin

**Files:**
- Modify: `tests/test_fiber.py`

**Interfaces:**
- Consumes: `link_eval.evaluate_link(link, profile, settings, reading_a, reading_b, ..., trend_rx_a=..., was_bad=...)`, helper `_link()`, `_reading()`, `PROFILE`, `FIBER_SETTINGS`.
- Produces: tes yang mengunci pemetaan severity dan anti-flapping di lapisan murni.

- [x] **Step 1: Tambahkan tes severity**

```python
def _predicted_issues(result):
    return [i for i in result["issues"] if i["kind"] == "fiber_predicted"]


def test_evaluate_link_predicted_severity_follows_project_scale():
    # 7 hari ke ambang waspada -> average (lebih berat dari warning).
    result = link_eval.evaluate_link(
        _link(), PROFILE, FIBER_SETTINGS, _reading(-14.5, -1.0), None,
        trend_rx_a=-0.5,
    )
    assert result["predictions"]["a"]["target"] == "warn"
    assert result["predictions"]["a"]["days"] == pytest.approx(7.0)
    assert _predicted_issues(result)[0]["severity"] == "average"

    # 8 hari ke ambang waspada -> warning.
    result = link_eval.evaluate_link(
        _link(), PROFILE, FIBER_SETTINGS, _reading(-14.8, -1.0), None,
        trend_rx_a=-0.175,
    )
    assert result["predictions"]["a"]["days"] == pytest.approx(8.0)
    assert _predicted_issues(result)[0]["severity"] == "warning"

    # 7 hari ke ambang kritis -> high.
    result = link_eval.evaluate_link(
        _link(), PROFILE, FIBER_SETTINGS, _reading(-18.5, -1.0), None,
        trend_rx_a=-0.5,
    )
    assert result["predictions"]["a"]["target"] == "crit"
    assert result["predictions"]["a"]["days"] == pytest.approx(7.0)
    assert _predicted_issues(result)[0]["severity"] == "high"

    # 11,67 hari ke ambang kritis -> average.
    result = link_eval.evaluate_link(
        _link(), PROFILE, FIBER_SETTINGS, _reading(-18.5, -1.0), None,
        trend_rx_a=-0.3,
    )
    assert result["predictions"]["a"]["days"] == pytest.approx(0.5 / (0.3 / 7))
    assert _predicted_issues(result)[0]["severity"] == "average"
```

- [x] **Step 2: Tambahkan tes close margin / anti-flapping**

```python
def test_evaluate_link_predicted_close_margin_prevents_flapping():
    settings = dict(FIBER_SETTINGS)
    settings.update({
        "fiber_predict_horizon_days": 14,
        "fiber_predict_close_margin_days": 3,
        "fiber_predict_min_slope_db_per_week": 0.1,
    })
    gap = 0.5  # rx -14.5, warn -15.0

    def evaluate(days, was_bad):
        slope = -gap * 7 / days
        return link_eval.evaluate_link(
            _link(), PROFILE, settings, _reading(-14.5, -1.0), None,
            trend_rx_a=slope, was_bad=was_bad,
        )

    # Di luar horizon, tetapi di dalam margin: hanya muncul saat sudah terbuka.
    assert not _predicted_issues(evaluate(15.0, set()))
    assert _predicted_issues(evaluate(15.0, {"fiber_predicted"}))

    # ETA berayun di sekitar horizon tidak menutup problem.
    for days in (13.0, 15.0, 16.5):
        assert _predicted_issues(evaluate(days, {"fiber_predicted"})), days

    # Baru hilang setelah melewati horizon + margin.
    assert not _predicted_issues(evaluate(18.0, {"fiber_predicted"}))
```

- [x] **Step 3: Jalankan tes**

Run:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_fiber.py::test_evaluate_link_predicted_severity_follows_project_scale tests/test_fiber.py::test_evaluate_link_predicted_close_margin_prevents_flapping -q -p no:cacheprovider
```

Expected: `2 passed` (karakterisasi implementasi yang sudah ada). Jika FAIL, perbaiki implementasi `link_eval` minimal dan jelaskan penyimpangan dari spec.

### Task 4: Tes dedupe dan alert sekali

**Files:**
- Modify: `tests/test_fiber_poller.py`

**Interfaces:**
- Consumes: `poller._dispatch_fiber_problem` (monkeypatch), `fresh_db.list_problems`.
- Produces: bukti evaluasi berulang tidak menggandakan problem dan tidak mengirim alert ulang.

- [x] **Step 1: Tambahkan tes dedupe**

```python
def test_poller_predicted_problem_deduped_and_alerted_once(fresh_db, monkeypatch):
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
```

- [x] **Step 2: Jalankan tes**

Run:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_fiber_poller.py::test_poller_predicted_problem_deduped_and_alerted_once -q -p no:cacheprovider
```

Expected: PASS. Jika FAIL, periksa `db.open_problem`/pemanggilan dispatch di poller.

### Task 5: Verifikasi suite terdampak dan suite penuh

**Files:**
- Test: `tests/test_fiber.py`, `tests/test_fiber_predict.py`, `tests/test_fiber_poller.py`, `tests/test_fiber_predict_api.py`, `tests/test_fiber_prediction_log.py`

- [x] **Step 1: Jalankan suite fiber terdampak**

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_fiber.py tests/test_fiber_predict.py tests/test_fiber_poller.py tests/test_fiber_predict_api.py tests/test_fiber_prediction_log.py -q -p no:cacheprovider
```

Expected: semua PASS.

- [x] **Step 2: Jalankan suite penuh**

```powershell
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider -n auto
```

Expected: semua PASS; tidak ada kegagalan baru.

- [x] **Step 3: Periksa diff hanya menyentuh file tugas**

```powershell
git status --short
git diff -- backend/poller.py tests/test_fiber.py tests/test_fiber_poller.py docs/superpowers/plans/2026-12-04-fiber-predicted-integration.md
```

Expected: hanya file tugas yang berubah; perubahan user lain tidak tersentuh.

- [x] **Step 4: Commit**

```powershell
git add backend/poller.py tests/test_fiber.py tests/test_fiber_poller.py docs/superpowers/plans/2026-12-04-fiber-predicted-integration.md
git commit -m "test(fiber): kunci severity, dedupe, dan close margin fiber_predicted"
```
