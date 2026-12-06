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


def test_map_uplink_editor_is_present_but_starts_hidden():
    html = _html()
    assert 'id="map-uplink-field" hidden' in html
    assert 'id="map-uplink-save" type="button" disabled' in html
