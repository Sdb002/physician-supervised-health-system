/* Feet and inches to centimetres and back. Run with `npm test`. */

import assert from "node:assert/strict";
import { test } from "node:test";

import { centimetres, feetAndInches } from "./height.ts";

test("feet and inches become centimetres", () => {
  assert.equal(centimetres(5, 3), 160);
  assert.equal(centimetres(5, 0), 152.4);
  assert.equal(centimetres(6, 0), 182.9);
  assert.equal(centimetres(4, 11.5), 151.1);
});

test("centimetres become feet and inches, to the half inch", () => {
  assert.deepEqual(feetAndInches(160), { feet: 5, inches: 3 });
  assert.deepEqual(feetAndInches(152.4), { feet: 5, inches: 0 });
  // 11.8 inches rounds up to the next foot, never to "5 ft 12 in"
  assert.deepEqual(feetAndInches(182.5), { feet: 6, inches: 0 });
  assert.deepEqual(feetAndInches(151), { feet: 4, inches: 11.5 });
});

test("a height survives the round trip to within half an inch", () => {
  for (let cm = 80; cm <= 230; cm += 0.5) {
    const { feet, inches } = feetAndInches(cm);
    assert.ok(inches >= 0 && inches < 12, `${cm} cm -> ${feet} ft ${inches} in`);
    assert.ok(Math.abs(centimetres(feet, inches) - cm) <= 0.64, `${cm} cm`);
  }
});
