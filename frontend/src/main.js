// 화면 동작을 연결하는 시작 파일입니다.

import { requestFortune } from "./api.js";
import { renderResult } from "./result.js";
import { normalizeDate, normalizeTime, validateBirth } from "./validate.js";

const $ = (id) => document.getElementById(id);
const FIELDS = ["birthDate", "birthTime"];
const SUBMIT_TEXT = "2027년 풀이 보기";
// 다시 시도하면 해결될 수 있는 오류
const RETRYABLE = ["INVALID_AI_RESPONSE", "AI_UNAVAILABLE", "AI_TIMEOUT", "NETWORK", "UNKNOWN"];

let locked = false; // 풀이 중이거나 재시도를 기다리는 동안 true

$("mock-notice").hidden = import.meta.env.MODE !== "mock";

// ---------- 오류 표시 ----------
function setFieldError(field, message) {
  $(`${field}-error`).textContent = message;
  $(field).setAttribute("aria-invalid", String(message !== ""));
}

function setFormError(message) {
  $("form-error").textContent = message;
  $("form-error").hidden = message === "";
}

function clearErrors() {
  FIELDS.forEach((field) => setFieldError(field, ""));
  setFormError("");
}

// ---------- 버튼 잠금 ----------
function setLoading(isLoading) {
  locked = isLoading;
  $("submit").disabled = isLoading;
  $("submit").textContent = isLoading ? "풀이하는 중" : SUBMIT_TEXT;
  $("submit").classList.toggle("loading", isLoading);
  $("progress").textContent = isLoading ? "사주를 계산하고 풀이를 쓰고 있어요. 30초 정도 걸릴 수 있습니다." : "";
  FIELDS.forEach((field) => ($(field).readOnly = isLoading));
}

function lockFor(seconds) {
  const endsAt = Date.now() + seconds * 1000;
  locked = true;
  $("submit").disabled = true;

  const tick = () => {
    const left = Math.ceil((endsAt - Date.now()) / 1000);
    if (left > 0) {
      $("submit").textContent = `${left}초 후 다시 시도`;
      return;
    }
    clearInterval(timer);
    locked = false;
    $("submit").disabled = false;
    $("submit").textContent = "다시 시도";
  };
  const timer = setInterval(tick, 250);
  tick();
}

// ---------- 제출 ----------
$("fortune-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (locked) return; // 여러 번 눌러도 요청은 한 번만 보냅니다

  FIELDS.forEach(normalizeField);
  clearErrors();

  const birthDate = $("birthDate").value;
  const birthTime = $("birthTime").value;
  const problems = validateBirth(birthDate, birthTime);
  if (problems.length > 0) {
    problems.forEach(({ field, message }) => setFieldError(field, message));
    $(problems[0].field).focus();
    return;
  }

  setLoading(true);
  try {
    const fortune = await requestFortune(birthDate, birthTime);
    renderResult(fortune);
    setLoading(false);
    showScreen("result");
  } catch (error) {
    setLoading(false);
    showError(error);
  }
});

function showError(error) {
  if (error.code === "INVALID_INPUT" && FIELDS.includes(error.field)) {
    setFieldError(error.field, error.message);
    $(error.field).focus();
    return;
  }
  setFormError(error.message);
  if (error.retryAfter > 0) lockFor(error.retryAfter);
  else if (RETRYABLE.includes(error.code)) $("submit").textContent = "다시 시도";
}

// ---------- 입력란 ----------
function normalizeField(field) {
  const normalize = field === "birthDate" ? normalizeDate : normalizeTime;
  $(field).value = normalize($(field).value);
}

FIELDS.forEach((field) => {
  $(field).addEventListener("blur", () => normalizeField(field));
  $(field).addEventListener("input", () => setFieldError(field, ""));
});

// ---------- 화면 전환 ----------
function showScreen(name) {
  $("input-screen").hidden = name !== "input";
  $("result-screen").hidden = name !== "result";
  window.scrollTo(0, 0);
  // 화면 낭독기 사용자도 화면이 바뀐 것을 알 수 있게 초점을 옮깁니다
  (name === "result" ? $("result-title") : $("birthDate")).focus();
}

$("restart").addEventListener("click", () => {
  $("fortune-form").reset();
  $("submit").textContent = SUBMIT_TEXT;
  clearErrors();
  $("pillars").replaceChildren();
  $("reading").replaceChildren();
  showScreen("input");
});
