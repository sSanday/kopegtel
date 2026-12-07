/* Proyeksi linier Rx untuk grafik detail link.
 * Fungsi murni tanpa DOM agar bisa diuji dengan node --test.
 */
(function (root, factory) {
  "use strict";
  const api = factory();
  if (typeof module === "object" && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.NMSFiberProjection = api;
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  const DAY_MS = 24 * 60 * 60 * 1000;

  function buildProjection(points, prediction) {
    if (!Array.isArray(points) || !prediction) return null;
    const days = Number(prediction.days);
    const slope = Number(prediction.slope_db_per_week);
    if (!Number.isFinite(days) || days <= 0) return null;
    if (!Number.isFinite(slope) || slope >= 0) return null;

    let anchor = null;
    for (const point of points) {
      if (point && Number.isFinite(point.x) && Number.isFinite(point.y)) {
        anchor = point;
      }
    }
    if (!anchor) return null;

    return {
      x: [anchor.x, anchor.x + days * DAY_MS],
      y: [anchor.y, anchor.y + (-slope) * (days / 7)],
    };
  }

  function etaDays(days) {
    const value = Number(days);
    if (!Number.isFinite(value) || value <= 0) return null;
    if (value < 1) return "<1";
    return String(Math.round(value));
  }

  return { DAY_MS, buildProjection, etaDays };
});
