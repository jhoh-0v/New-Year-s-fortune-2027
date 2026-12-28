// 백엔드와 통신하는 곳입니다 (README 3장).

const URL = "/api/v1/fortunes";
const TIMEOUT_MS = 40_000; // 백엔드가 AI를 최대 30초 기다리므로 그보다 길게 둡니다
const DEFAULT_RETRY_SECONDS = 30; // Retry-After를 읽을 수 없을 때

const GANJI = /^[갑을병정무기경신임계][자축인묘진사오미신유술해]$/;

export class ApiError extends Error {
  constructor(code, message, { field = null, retryAfter = 0 } = {}) {
    super(message);
    this.code = code;
    this.field = field;
    this.retryAfter = retryAfter;
  }
}

export async function requestFortune(birthDate, birthTime) {
  let response;
  let body;
  try {
    response = await fetch(URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ birthDate, birthTime }),
      cache: "no-store",
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
    body = await response.json();
  } catch {
    // 연결 실패, 시간 초과, JSON이 아닌 응답
    throw new ApiError("NETWORK", "서버에 연결하지 못했습니다. 잠시 후 다시 시도해 주세요.");
  }

  if (!response.ok) {
    const { code, message, field } = body?.error ?? {};
    throw new ApiError(code ?? "UNKNOWN", message || "문제가 생겼습니다. 잠시 후 다시 시도해 주세요.", {
      field,
      retryAfter: response.status === 429 ? readRetryAfter(response) : 0,
    });
  }

  // 일부가 빠진 결과는 보여 주지 않습니다
  if (!isComplete(body)) {
    throw new ApiError("INVALID_AI_RESPONSE", "풀이를 완성하지 못했습니다. 다시 시도해 주세요.");
  }
  return body;
}

function readRetryAfter(response) {
  const seconds = Number(response.headers.get("Retry-After"));
  return seconds > 0 ? Math.ceil(seconds) : DEFAULT_RETRY_SECONDS;
}

function isComplete(body) {
  const { chart, reading } = body ?? {};
  const isGanji = (value) => typeof value === "string" && GANJI.test(value);
  const isText = (value) => typeof value === "string" && value.trim() !== "";

  return (
    Number.isInteger(chart?.targetYear) &&
    isGanji(chart.targetGanji) &&
    ["year", "month", "day", "hour"].every((key) => isGanji(chart.pillars?.[key])) &&
    ["overview", "career", "wealth", "relationships", "action"].every((key) => isText(reading?.[key]))
  );
}
