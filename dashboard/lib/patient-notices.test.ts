/* The patient menu's notices. Run with `npm test`. */

import assert from "node:assert/strict";
import { test } from "node:test";

import { newestReady, openedReport } from "./patient-notices.ts";

test("the newest approved report is the one the menu can mark new", () => {
  const items = [
    { visit: { id: 9 }, report_ready: false },
    { visit: { id: 7 }, report_ready: true },
    { visit: { id: 4 }, report_ready: true },
  ];
  // a newer visit still under review is not a plan the patient can read
  assert.equal(newestReady(items), 7);
  assert.equal(newestReady([]), 0);
});

test("opening a report page is what counts as having seen it", () => {
  assert.equal(openedReport("/patient/reports/12"), 12);
  assert.equal(openedReport("/patient/reports/12/"), 12);
  assert.equal(openedReport("/patient/reports"), null);
  assert.equal(openedReport("/patient"), null);
});
