"""API prediksi degradasi fiber: validasi setting dan ringkasan link berisiko."""

import sys
from datetime import datetime, timedelta, timezone

import pytest
from werkzeug.security import generate_password_hash

sys.path.insert(0, "backend")

import app as app_module

PASSWORD = "fiber-predict-test-password"

_DEVICE = {
    "name": "Uji Prediksi API",
    "ip": "10.0.0.2",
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


@pytest.fixture()
def client():
    app_module.app.config["TESTING"] = True
    with app_module.app.test_client() as client:
        yield client


def _mk_admin(db_module):
    db_module.create_user(
        "predadmin",
        generate_password_hash(PASSWORD),
        role="admin",
        must_change_password=0,
    )


def _login(client):
    response = client.post(
        "/api/login", json={"username": "predadmin", "password": PASSWORD}
    )
    assert response.status_code == 200, response.get_json()
    return response.get_json()["csrf_token"]


def _seed_link(db_module, device_id, *, name="Link Prediksi API", device_b_id=None, port_b=None):
    profile_id = db_module.create_optical_profile(
        {
            "name": f"Profil {name}",
            "description": "",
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


def _hourly_trend(db_module, device_id, port, start_rx, end_rx, *, hours=72, end_hours_ago=25):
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


def test_optical_settings_validate_prediction_limits(client, fresh_db):
    _mk_admin(fresh_db)
    headers = {"X-CSRF-Token": _login(client)}

    ok = client.put(
        "/api/optical/settings",
        json={
            "fiber_predict_horizon_days": 21,
            "fiber_predict_min_slope_db_per_week": 0.2,
            "fiber_predict_close_margin_days": 5,
        },
        headers=headers,
    )
    assert ok.status_code == 200, ok.get_json()
    settings = ok.get_json()["settings"]
    assert settings["fiber_predict_horizon_days"] == 21
    assert settings["fiber_predict_min_slope_db_per_week"] == pytest.approx(0.2)
    assert settings["fiber_predict_close_margin_days"] == 5

    for bad in (
        {"fiber_predict_horizon_days": 0},
        {"fiber_predict_horizon_days": "bukan-angka"},
        {"fiber_predict_min_slope_db_per_week": 0},
        {"fiber_predict_min_slope_db_per_week": 6},
        {"fiber_predict_close_margin_days": 31},
    ):
        response = client.put("/api/optical/settings", json=bad, headers=headers)
        assert response.status_code == 400, bad


def test_optical_summary_exposes_at_risk_links(client, fresh_db):
    _mk_admin(fresh_db)
    _login(client)
    device_id = fresh_db.create_device(_DEVICE)
    link_id = _seed_link(fresh_db, device_id)
    _cached_prediction(fresh_db, link_id, days=4.0)

    response = client.get("/api/optical/summary")
    assert response.status_code == 200, response.get_json()
    summary = response.get_json()

    assert summary["links_at_risk"] == 1
    assert len(summary["at_risk_links"]) == 1
    item = summary["at_risk_links"][0]
    assert item["link_id"] == link_id
    assert item["side"] == "A"
    assert item["days"] == pytest.approx(4.0)
    assert item["target"] == "warn"
    assert item["threshold_dbm"] == pytest.approx(-15.0)
    assert item["slope_db_per_week"] == pytest.approx(-0.5)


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
    assert evaluation["rx_a_dbm"] is not None
    assert evaluation["rx_b_dbm"] is not None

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
