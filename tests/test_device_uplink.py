"""Tes endpoint uplink topologi dan nama induk di /api/topology."""

import os
import sys

import pytest
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "backend"))

import app as app_module  # noqa: E402

PASSWORD = "uplink-test-password-123"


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
    assert fresh_db.get_device(child)["parent_id"] is None


def test_patch_uplink_rejects_self_missing_parent_and_missing_key(client, fresh_db):
    device = fresh_db.create_device(_payload("perangkat-uji", "10.40.1.1"))
    _user(fresh_db, "uplink-admin-2", "admin")
    csrf = _login(client, "uplink-admin-2")
    headers = {"X-CSRF-Token": csrf}

    response = client.patch(
        f"/api/devices/{device}/uplink", json={"parent_id": device}, headers=headers
    )
    assert response.status_code == 400
    assert response.get_json()["error"] == "Perangkat tidak boleh menjadi uplink dirinya sendiri."

    response = client.patch(
        f"/api/devices/{device}/uplink", json={"parent_id": 999999}, headers=headers
    )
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
