"""Pemantauan ringan NMS Kopegtel (R10) - read-only, tanpa dependensi baru.

Ringkasan:
- Membaca ekor logs/nms.log (dibatasi --max-bytes) dan menghitung WARNING,
  ERROR, CRITICAL dalam jendela waktu lokal host.
- Mengelompokkan sinyal penting: poll overrun, run_check skipped, kegagalan
  Telegram URLError, dan sisanya.
- Memeriksa GET /healthz (health endpoint bawaan aplikasi) dengan timeout ketat.

Tidak membaca .env/database, tidak mengubah layanan, dan tidak menulis berkas
kecuali --out diberikan.

Contoh:
    .\\.venv\\Scripts\\python.exe tools\\monitor_ringan.py
    .\\.venv\\Scripts\\python.exe tools\\monitor_ringan.py --window-minutes 15 --json
    .\\.venv\\Scripts\\python.exe tools\\monitor_ringan.py --out laporan\\monitor-ringan.txt

Exit code: 0 sehat (WARNING masih ditampilkan sebagai PERHATIAN),
1 GAGAL (healthz gagal, log tidak terbaca, ada ERROR/CRITICAL, atau WARNING
bila --fail-on-warning), 2 argumen/IO error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from collections import deque
from datetime import datetime, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DEFAULT_LOG = BASE_DIR / "logs" / "nms.log"
DEFAULT_HEALTH_URL = "http://127.0.0.1:5000/healthz"
DEFAULT_WINDOW_MINUTES = 60
DEFAULT_MAX_BYTES = 1_048_576
DEFAULT_TIMEOUT = 3.0

ANOMALY_LEVELS = ("WARNING", "ERROR", "CRITICAL")
CATEGORY_KEYS = (
    "poll_overrun",
    "run_check_skipped",
    "telegram_url_error",
    "other",
)
RECENT_LIMIT = 5
MESSAGE_LIMIT = 160

LOG_LINE_RE = re.compile(
    r"^(?P<ts>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}),\d{3}\s+"
    r"(?P<level>DEBUG|INFO|WARNING|ERROR|CRITICAL)\s+"
    r"\[(?P<logger>[^\]]+)\]\s?(?P<message>.*)$"
)


def parse_line(line):
    """Kembalikan dict {ts, level, logger, message} atau None bila bukan log."""
    match = LOG_LINE_RE.match(line.rstrip("\r\n"))
    if not match:
        return None
    try:
        ts = datetime.strptime(match.group("ts"), "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None
    return {
        "ts": ts,
        "level": match.group("level"),
        "logger": match.group("logger"),
        "message": match.group("message"),
    }


def _clean_message(message, limit=MESSAGE_LIMIT):
    text = " ".join(str(message).split())
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 3)].rstrip() + "..."


def classify(level, message):
    """Kelompokkan baris non-INFO ke kategori tetap."""
    if level not in ANOMALY_LEVELS:
        return None
    lower = message.lower()
    if "melewati interval" in lower and "poll" in lower:
        return "poll_overrun"
    if "maximum number of running instances reached" in lower or (
        "run_check" in lower and "skipped" in lower
    ):
        return "run_check_skipped"
    if "telegram" in lower and (
        "urlerror" in lower or "gagal menghubungi" in lower
    ):
        return "telegram_url_error"
    return "other"


def _empty_summary(path, window_minutes, now):
    since = now - timedelta(minutes=window_minutes)
    return {
        "path": str(path),
        "exists": False,
        "error": None,
        "file_size": 0,
        "read_bytes": 0,
        "truncated": False,
        "window_minutes": window_minutes,
        "window_start": since.isoformat(sep=" ", timespec="seconds"),
        "window_end": now.isoformat(sep=" ", timespec="seconds"),
        "counts": {level: 0 for level in ANOMALY_LEVELS},
        "categories": {key: 0 for key in CATEGORY_KEYS},
        "lines_in_window": 0,
        "recent": [],
    }


def _read_tail(path, max_bytes):
    with open(path, "rb") as handle:
        handle.seek(0, 2)
        file_size = handle.tell()
        start = max(0, file_size - max_bytes)
        handle.seek(start)
        raw = handle.read(max_bytes)
    truncated = start > 0
    read_bytes = len(raw)
    if truncated:
        # Buang baris pertama yang kemungkinan terpotong di tengah.
        newline = raw.find(b"\n")
        raw = raw[newline + 1 :] if newline != -1 else b""
    return raw.decode("utf-8", errors="replace"), file_size, read_bytes, truncated


def summarize_log(path, now=None, window_minutes=DEFAULT_WINDOW_MINUTES,
                  max_bytes=DEFAULT_MAX_BYTES):
    """Baca ekor log dan ringkas WARNING/ERROR/CRITICAL dalam jendela waktu."""
    if now is None:
        now = datetime.now()
    elif now.tzinfo is not None:
        now = now.astimezone().replace(tzinfo=None)
    path = Path(path)
    summary = _empty_summary(path, window_minutes, now)
    since = now - timedelta(minutes=window_minutes)
    try:
        text, file_size, read_bytes, truncated = _read_tail(path, max_bytes)
    except FileNotFoundError:
        summary["error"] = "log tidak ditemukan"
        return summary
    except OSError as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"
        return summary

    summary.update(
        exists=True,
        file_size=file_size,
        read_bytes=read_bytes,
        truncated=truncated,
    )
    recent = deque(maxlen=RECENT_LIMIT)
    for raw_line in text.splitlines():
        parsed = parse_line(raw_line)
        if parsed is None:
            continue
        ts = parsed["ts"]
        if ts < since or ts > now:
            continue
        summary["lines_in_window"] += 1
        level = parsed["level"]
        if level not in ANOMALY_LEVELS:
            continue
        category = classify(level, parsed["message"])
        summary["counts"][level] += 1
        summary["categories"][category] += 1
        recent.append(
            {
                "ts": ts.isoformat(sep=" ", timespec="seconds"),
                "level": level,
                "logger": parsed["logger"],
                "message": _clean_message(parsed["message"]),
                "category": category,
            }
        )
    summary["recent"] = list(recent)
    return summary


def _parse_health_body(raw):
    text = raw.decode("utf-8", errors="replace").strip()
    body_status = None
    try:
        data = json.loads(text)
    except (ValueError, TypeError):
        data = None
    if isinstance(data, dict) and isinstance(data.get("status"), str):
        body_status = data["status"]
    return body_status, text[:120]


def _clean_error(error):
    return _clean_message(f"{type(error).__name__}: {error}", limit=200)


def check_healthz(url=DEFAULT_HEALTH_URL, timeout=DEFAULT_TIMEOUT):
    """GET /healthz tanpa proxy lingkungan; kembalikan status terstruktur."""
    result = {
        "url": url,
        "ok": False,
        "status_code": None,
        "body_status": None,
        "error": None,
    }
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "nms-monitor-ringan/1.0",
        },
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(request, timeout=timeout) as response:
            status_code = getattr(response, "status", None) or response.getcode()
            raw = response.read(4096)
            body_status, body_text = _parse_health_body(raw)
            result["status_code"] = status_code
            result["body_status"] = body_status
            result["ok"] = status_code == 200 and body_status == "ok"
            if not result["ok"]:
                result["error"] = (
                    f"HTTP {status_code} status={body_status or body_text!r}"
                )[:200]
    except urllib.error.HTTPError as exc:
        try:
            raw = exc.read(4096)
        except OSError:
            raw = b""
        body_status, body_text = _parse_health_body(raw)
        result["status_code"] = exc.code
        result["body_status"] = body_status
        result["error"] = (
            f"HTTP {exc.code} status={body_status or body_text!r}"
        )[:200]
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        result["error"] = _clean_error(exc)
    return result


def build_report(log_summary, health, fail_on_warning=False):
    """Gabungkan ringkasan log dan healthz menjadi status + exit code."""
    counts = log_summary["counts"]
    errors = counts["ERROR"] + counts["CRITICAL"]
    log_ok = bool(log_summary.get("exists")) and not log_summary.get("error")
    base_fail = (not health["ok"]) or (not log_ok) or errors > 0
    if base_fail:
        status = "GAGAL"
    elif counts["WARNING"] > 0:
        status = "PERHATIAN"
    else:
        status = "OK"
    exit_code = 1 if base_fail or (
        fail_on_warning and counts["WARNING"] > 0
    ) else 0
    return {
        "status": status,
        "healthy": not base_fail,
        "exit_code": exit_code,
        "log": log_summary,
        "health": health,
    }


def render_text(report):
    summary = report["log"]
    health = report["health"]
    counts = summary["counts"]
    categories = summary["categories"]
    lines = [f"Status: {report['status']}"]
    if summary.get("exists"):
        suffix = " (hanya ekor log yang dipindai)" if summary.get("truncated") else ""
        lines.append(
            f"Log: {summary['path']} | ukuran={summary['file_size']} byte | "
            f"dipindai={summary['read_bytes']} byte | jendela="
            f"{summary['window_minutes']} menit sejak {summary['window_start']}{suffix}"
        )
    else:
        lines.append(
            f"Log: {summary['path']} | TIDAK TERBACA: {summary.get('error')}"
        )
    health_line = (
        f"Kesehatan: {'OK' if health['ok'] else 'GAGAL'} | GET {health['url']} "
        f"-> HTTP {health['status_code']} status={health['body_status']}"
    )
    if health.get("error"):
        health_line += f" ({health['error']})"
    lines.append(health_line)
    lines.append(
        f"Ringkasan: WARNING={counts['WARNING']} ERROR={counts['ERROR']} "
        f"CRITICAL={counts['CRITICAL']}"
    )
    lines.append(
        "Kategori: "
        + " ".join(f"{key}={categories[key]}" for key in CATEGORY_KEYS)
    )
    if summary["recent"]:
        lines.append("Kejadian terakhir non-INFO (maks 5):")
        for item in summary["recent"]:
            lines.append(
                f"  {item['ts']} {item['level']} [{item['logger']}] "
                f"{item['message']} (kategori={item['category']})"
            )
    else:
        lines.append("Kejadian non-INFO dalam jendela: tidak ada")
    return "\n".join(lines)


def _positive_int(value):
    parsed = int(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("harus lebih besar dari 0")
    return parsed


def _positive_float(value):
    parsed = float(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("harus lebih besar dari 0")
    return parsed


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=(
            "Pemantauan ringan read-only: ringkasan WARNING/ERROR logs/nms.log "
            "dan pemeriksaan /healthz."
        )
    )
    parser.add_argument(
        "--log",
        default=str(DEFAULT_LOG),
        help="Lokasi logs/nms.log (default: %(default)s)",
    )
    parser.add_argument(
        "--window-minutes",
        type=_positive_int,
        default=DEFAULT_WINDOW_MINUTES,
        help="Jendela waktu ringkasan dalam menit (default: %(default)s)",
    )
    parser.add_argument(
        "--max-bytes",
        type=_positive_int,
        default=DEFAULT_MAX_BYTES,
        help="Batas byte ekor log yang dipindai (default: %(default)s)",
    )
    parser.add_argument(
        "--health-url",
        default=DEFAULT_HEALTH_URL,
        help="URL health check (default: %(default)s)",
    )
    parser.add_argument(
        "--timeout",
        type=_positive_float,
        default=DEFAULT_TIMEOUT,
        help="Timeout health check dalam detik (default: %(default)s)",
    )
    parser.add_argument(
        "--fail-on-warning",
        action="store_true",
        help="Kembalikan exit code 1 bila ada WARNING",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Keluarkan laporan JSON",
    )
    parser.add_argument(
        "--out",
        help="Tulis laporan ke berkas ini (selain stdout)",
    )
    args = parser.parse_args(argv)

    now = datetime.now()
    summary = summarize_log(
        args.log,
        now=now,
        window_minutes=args.window_minutes,
        max_bytes=args.max_bytes,
    )
    health = check_healthz(args.health_url, args.timeout)
    report = build_report(summary, health, fail_on_warning=args.fail_on_warning)
    if args.json:
        output = json.dumps(report, ensure_ascii=False, indent=2)
    else:
        output = render_text(report)
    print(output)
    if args.out:
        try:
            Path(args.out).write_text(output + "\n", encoding="utf-8")
        except OSError as exc:
            print(f"Gagal menulis --out: {exc}", file=sys.stderr)
            return 2
    return report["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
