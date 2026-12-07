const test = require("node:test");
const assert = require("node:assert/strict");
const path = require("node:path");

const projection = require(
  path.join(__dirname, "..", "..", "assets", "js", "fiber-projection.js")
);

test("buildProjection extends the last valid point to the predicted day", () => {
  const points = [
    { x: 1_000, y: 10.0 },
    { x: 2_000, y: 10.4 },
  ];
  const result = projection.buildProjection(points, {
    days: 7,
    slope_db_per_week: -0.5,
  });

  assert.deepEqual(result.x, [2_000, 2_000 + 7 * projection.DAY_MS]);
  assert.equal(result.y[0], 10.4);
  assert.equal(result.y[1], 10.9);
});

test("buildProjection returns null without usable points", () => {
  assert.equal(projection.buildProjection([], { days: 7, slope_db_per_week: -0.5 }), null);
  assert.equal(projection.buildProjection(null, { days: 7, slope_db_per_week: -0.5 }), null);
  assert.equal(
    projection.buildProjection([{ x: Number.NaN, y: 10 }], { days: 7, slope_db_per_week: -0.5 }),
    null
  );
});

test("buildProjection rejects flat or improving trends", () => {
  const points = [{ x: 1_000, y: 10.0 }];
  assert.equal(projection.buildProjection(points, { days: 7, slope_db_per_week: 0 }), null);
  assert.equal(projection.buildProjection(points, { days: 7, slope_db_per_week: 0.2 }), null);
  assert.equal(projection.buildProjection(points, { days: 7, slope_db_per_week: null }), null);
});

test("buildProjection rejects a missing or non-positive ETA", () => {
  const points = [{ x: 1_000, y: 10.0 }];
  assert.equal(projection.buildProjection(points, { days: 0, slope_db_per_week: -0.5 }), null);
  assert.equal(projection.buildProjection(points, { days: -2, slope_db_per_week: -0.5 }), null);
  assert.equal(projection.buildProjection(points, { slope_db_per_week: -0.5 }), null);
});

test("etaDays keeps a sub-day estimate visible", () => {
  assert.equal(projection.etaDays(0.4), "<1");
  assert.equal(projection.etaDays(0.999), "<1");
  assert.equal(projection.etaDays(1), "1");
  assert.equal(projection.etaDays(9.4), "9");
  assert.equal(projection.etaDays(9.6), "10");
  assert.equal(projection.etaDays(null), null);
  assert.equal(projection.etaDays(0), null);
});
