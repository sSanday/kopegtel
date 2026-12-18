"""Regresi audit 18 Des 2026: log pengujian tidak boleh masuk logs/nms.log."""

import logging
import os

import config


def test_log_pengujian_terisolasi_dari_log_repo():
    repo_log = os.path.normcase(os.path.abspath(os.path.join(config.BASE_DIR, "logs", "nms.log")))
    log_dir = os.path.normcase(os.path.abspath(config.LOGS_DIR))
    assert log_dir != os.path.dirname(repo_log), (
        "LOGS_DIR pengujian masih menunjuk ke folder logs repositori"
    )

    file_handlers = [h for h in logging.getLogger().handlers if isinstance(h, logging.FileHandler)]
    assert file_handlers, "setup_logging() harus memasang file handler"
    for handler in file_handlers:
        target = os.path.normcase(os.path.abspath(handler.baseFilename))
        assert target != repo_log, f"handler log pengujian menulis ke log repo: {target}"
