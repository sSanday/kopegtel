"""Fixture pytest: database dan log sementara per sesi, env uji (bukan .env asli)."""

import os
import shutil
import sys
import tempfile

import pytest

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_test_dir = tempfile.mkdtemp(prefix="nms-test-")
os.environ["DATABASE_PATH"] = os.path.join(_test_dir, "test.db")
os.environ["SECRET_KEY"] = "test-secret-key-0123456789abcdef0123456789abcdef"
os.environ["ENCRYPTION_KEY"] = "9fG9f2iVfTq7Zuk5rxlb3bMaOQrVvZ3kM7yD5KBmUE8="  # kunci Fernet khusus uji
os.environ["ADMIN_USERNAME"] = "admin"
os.environ["ADMIN_PASSWORD"] = "admin-test-password"
os.environ["ALLOWED_NETWORKS"] = ""

sys.path.insert(0, os.path.join(BASE_DIR, "backend"))

import config  # noqa: E402

# Isolasi log pengujian: setup_logging() menulis ke LOGS_DIR; arahkan ke
# direktori sementara agar suite tidak pernah menyentuh logs/nms.log repo.
config.LOGS_DIR = os.path.join(_test_dir, "logs")

import app as app_module  # noqa: E402
import db  # noqa: E402

_SCHEMA_TEMPLATE = os.path.join(_test_dir, "schema-template.db")


def _build_schema_template():
    """Bangun skema sekali; setiap fresh_db cukup menyalin hasilnya."""
    session_path = db.connection.DB_PATH
    with db.connection._lock:
        if db.connection._conn is not None:
            db.connection._conn.close()
        db.connection._conn = None
        db.connection.DB_PATH = _SCHEMA_TEMPLATE
        db.DB_PATH = _SCHEMA_TEMPLATE
    db.init_db()
    with db.connection._lock:
        conn = db.connection._conn
        if conn is not None:
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            conn.close()
        db.connection._conn = None
        db.connection.DB_PATH = session_path
        db.DB_PATH = session_path


_build_schema_template()

# Sama seperti entrypoint produksi: skema + akun admin dibuat secara eksplisit,
# bukan sebagai efek samping impor app.
app_module.bootstrap()


@pytest.fixture()
def fresh_db(tmp_path, monkeypatch):
    """Database sementara per-test (terisolasi)."""
    path = str(tmp_path / "test.db")
    shutil.copyfile(_SCHEMA_TEMPLATE, path)
    monkeypatch.setenv("DATABASE_PATH", path)
    # db package: DB_PATH asli ada di connection; package namespace hanya alias.
    for target in (db, db.connection):
        monkeypatch.setattr(target, "DB_PATH", path)
        with db.connection._lock:
            if getattr(target, "_conn", None) is not None:
                target._conn.close()
            target._conn = None
    try:
        yield db
    finally:
        # Tutup koneksi sebelum monkeypatch mengembalikan DB_PATH. Tanpa ini
        # tes berikutnya mewarisi koneksi ke database sementara tes ini.
        with db.connection._lock:
            for target in (db, db.connection):
                if getattr(target, "_conn", None) is not None:
                    target._conn.close()
                target._conn = None
