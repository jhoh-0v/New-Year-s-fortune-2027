import assert from "node:assert/strict";
import { test } from "node:test";
import { normalizeDate, normalizeTime, validateBirth } from "../src/validate.js";

const NOW = Date.parse("2026-12-28T15:00:00+09:00");
const fields = (date, time) => validateBirth(date, time, NOW).map((problem) => problem.field);

test("올바른 입력은 통과한다", () => {
  assert.deepEqual(fields("2000-01-07", "12:30"), []);
  assert.deepEqual(fields("2000-02-29", "00:00"), []);
  assert.deepEqual(fields("1901-01-01", "23:59"), []);
});

test("없는 날짜와 범위 밖 날짜를 거절한다", () => {
  for (const date of ["", "2001-02-29", "2000-13-01", "1900-12-31", "2000-1-7", "abcd"]) {
    assert.deepEqual(fields(date, "12:30"), ["birthDate"], date);
  }
});

test("잘못된 시각을 거절한다", () => {
  for (const time of ["", "24:00", "12:60", "9:30"]) {
    assert.deepEqual(fields("2000-01-07", time), ["birthTime"], time);
  }
});

test("한국 표준시 기준 미래를 거절한다", () => {
  assert.deepEqual(fields("2026-12-28", "15:00"), []);
  assert.deepEqual(fields("2026-12-28", "15:01"), ["birthTime"]);
  assert.deepEqual(fields("2026-12-29", "00:00"), ["birthDate"]);
});

test("숫자만 입력해도 형식을 맞춘다", () => {
  assert.equal(normalizeDate(" 20000107 "), "2000-01-07");
  assert.equal(normalizeTime("1230"), "12:30");
});
