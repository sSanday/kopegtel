"""Tes R10: pemantauan ringan read-only (tools/monitor_ringan.py).

Tes tidak memanggil layanan live; server healthz palsu berjalan di loopback
dengan port sementara dan log memakai berkas sementara.
"""

import json
import socket
import threading
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from tools import monitor_ringan as mr


def _serve_health(status=200, body=b'{"status":"ok"}'):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 - API http.server
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_address[1]}/healthz"
    return server, url


def test_parse_line_extracts_fields_and_rejects_unformatted():
    line = (
        "2026-12-19 02:37:40,899 WARNING [nms.poller] Poll perangkat 6 "
        "selesai dalam 73.626 detik (melewati interval 60 detik). Tahap: ping=4.328s"
    )
    parsed = mr.parse_line(line)
    assert parsed["level"] == "WARNING"
    assert parsed["logger"] == "nms.poller"
    assert parsed["ts"] == datetime(2026, 12, 19, 2, 37, 40)
    assert "Tahap: ping=4.328s" in parsed["message"]
    assert mr.parse_line("baris tanpa format") is None
    assert mr.parse_line("") is None


def test_summarize_log_counts_window_categories_and_recent(tmp_path):
    now = datetime(2026, 12, 19, 3, 0, 0)
    log = tmp_path / "nms.log"
    lines = [
        "2026-12-19 01:00:00,000 WARNING [nms.poller] Poll perangkat 6 selesai "
        "dalam 70.000 detik (melewati interval 60 detik).",
        "2026-12-19 02:30:00,000 INFO [nms.poller] Poll normal",
        '2026-12-19 02:37:27,431 WARNING [apscheduler.scheduler] Execution of job '
        '"run_check (trigger: interval[0:01:00], next run at: 2026-12-19 02:37:27 +07)" '
        "skipped: maximum number of running instances reached (1)",
        "2026-12-19 02:37:40,899 WARNING [nms.poller] Poll perangkat 6 selesai "
        "dalam 73.626 detik (melewati interval 60 detik). Tahap: ping=4.328s",
        "2026-12-19 02:38:00,000 WARNING [nms.alerts] Gagal menghubungi Telegram (URLError)",
        "2026-12-19 02:39:00,000 ERROR [nms.test] Contoh error",
        "baris tanpa format",
        "2026-12-19 02:40:00,000 INFO [nms.test] info lain",
        "2026-12-19 03:10:00,000 ERROR [nms.test] di luar jendela (masa depan)",
    ]
    log.write_text("\n".join(lines) + "\n", encoding="utf-8")

    summary = mr.summarize_log(log, now=now, window_minutes=60)

    assert summary["exists"] is True
    assert summary["error"] is None
    assert summary["counts"] == {"WARNING": 3, "ERROR": 1, "CRITICAL": 0}
    assert summary["categories"] == {
        "poll_overrun": 1,
        "run_check_skipped": 1,
        "telegram_url_error": 1,
        "other": 1,
    }
    assert len(summary["recent"]) == 4
    assert summary["recent"][0]["category"] == "run_check_skipped"
    assert summary["recent"][-1]["level"] == "ERROR"
    assert all(item["ts"] >= "2026-12-19 02:00:00" for item in summary["recent"])


def test_summarize_log_truncated_tail_ignores_partial_first_line(tmp_path):
    log = tmp_path / "nms.log"
    old_line = (
        "2026-12-19 02:10:00,000 WARNING [nms.poller] Poll perangkat 6 selesai "
        "dalam 61.000 detik (melewati interval 60 detik).\n"
    )
    new_line = "2026-12-19 02:20:00,000 ERROR [nms.test] error baru\n"
    log.write_text(old_line + new_line, encoding="utf-8")
    max_bytes = len(new_line.encode("utf-8")) + 10  # mulai di tengah old_line

    summary = mr.summarize_log(
        log,
        now=datetime(2026, 12, 19, 2, 30, 0),
        window_minutes=60,
        max_bytes=max_bytes,
    )

    assert summary["truncated"] is True
    assert summary["counts"] == {"WARNING": 0, "ERROR": 1, "CRITICAL": 0}
    assert len(summary["recent"]) == 1
    assert summary["recent"][0]["message"] == "error baru"


def test_summarize_log_missing_file_reports_error(tmp_path):
    summary = mr.summarize_log(
        tmp_path / "tidak-ada.log",
        now=datetime(2026, 12, 19, 3, 0, 0),
        window_minutes=60,
    )
    assert summary["exists"] is False
    assert summary["error"]
    assert summary["counts"] == {"WARNING": 0, "ERROR": 0, "CRITICAL": 0}

    report = mr.build_report(summary, {"ok": True, "url": "x", "status_code": 200,
                                       "body_status": "ok", "error": None})
    assert report["status"] == "GAGAL"
    assert report["healthy"] is False
    assert report["exit_code"] == 1


def test_check_healthz_ok_and_503_and_connection_refused():
    server, url = _serve_health(200, b'{"status":"ok"}')
    try:
        health = mr.check_healthz(url, timeout=2.0)
        assert health["ok"] is True
        assert health["status_code"] == 200
        assert health["body_status"] == "ok"
        assert health["error"] is None
    finally:
        server.shutdown()
        server.server_close()

    server, url = _serve_health(503, b'{"status":"error"}')
    try:
        health = mr.check_healthz(url, timeout=2.0)
        assert health["ok"] is False
        assert health["status_code"] == 503
        assert health["body_status"] == "error"
    finally:
        server.shutdown()
        server.server_close()

    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    health = mr.check_healthz(f"http://127.0.0.1:{port}/healthz", timeout=1.0)
    assert health["ok"] is False
    assert health["status_code"] is None
    assert health["error"]


def test_build_report_status_warning_and_fail_on_warning(tmp_path):
    now = datetime(2026, 12, 19, 3, 0, 0)
    log = tmp_path / "nms.log"
    log.write_text(
        "2026-12-19 02:55:00,000 WARNING [nms.poller] Poll perangkat 6 selesai "
        "dalam 70.000 detik (melewati interval 60 detik).\n",
        encoding="utf-8",
    )
    summary = mr.summarize_log(log, now=now, window_minutes=60)
    health_ok = {"ok": True, "url": "http://127.0.0.1:5000/healthz",
                 "status_code": 200, "body_status": "ok", "error": None}

    report = mr.build_report(summary, health_ok)
    assert report["status"] == "PERHATIAN"
    assert report["healthy"] is True
    assert report["exit_code"] == 0

    strict = mr.build_report(summary, health_ok, fail_on_warning=True)
    assert strict["exit_code"] == 1

    bad_health = dict(health_ok, ok=False, status_code=503, body_status="error")
    failed = mr.build_report(summary, bad_health)
    assert failed["status"] == "GAGAL"
    assert failed["exit_code"] == 1

    log_error = tmp_path / "error.log"
    log_error.write_text(
        "2026-12-19 02:55:00,000 ERROR [nms.test] kegagalan\n", encoding="utf-8"
    )
    error_summary = mr.summarize_log(log_error, now=now, window_minutes=60)
    errored = mr.build_report(error_summary, health_ok)
    assert errored["status"] == "GAGAL"
    assert errored["exit_code"] == 1


def test_main_cli_json_output_and_out_file(tmp_path, capsys):
    log = tmp_path / "nms.log"
    stamp = (datetime.now() - timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S,000")
    log.write_text(
        f"{stamp} WARNING [nms.poller] Poll perangkat 6 selesai dalam 70.000 detik "
        "(melewati interval 60 detik).\n",
        encoding="utf-8",
    )
    server, url = _serve_health(200, b'{"status":"ok"}')
    out_path = tmp_path / "ringkasan.json"
    try:
        code = mr.main([
            "--log", str(log),
            "--window-minutes", "60",
            "--health-url", url,
            "--timeout", "2",
            "--json",
            "--out", str(out_path),
        ])
    finally:
        server.shutdown()
        server.server_close()

    assert code == 0
    stdout_text = capsys.readouterr().out
    report = json.loads(stdout_text)
    assert report["status"] == "PERHATIAN"
    assert report["log"]["counts"]["WARNING"] == 1
    assert report["health"]["ok"] is True
    assert out_path.read_text(encoding="utf-8") == stdout_text

    server, url = _serve_health(503, b'{"status":"error"}')
    try:
        code = mr.main([
            "--log", str(log),
            "--window-minutes", "60",
            "--health-url", url,
            "--timeout", "2",
            "--json",
        ])
    finally:
        server.shutdown()
        server.server_close()
    assert code == 1
    unhealthy = json.loads(capsys.readouterr().out)
    assert unhealthy["status"] == "GAGAL"
    assert unhealthy["health"]["ok"] is False
