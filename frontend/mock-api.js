// 백엔드가 없어도 화면을 개발할 수 있게 해 주는 가짜 API입니다.
// npm run dev:mock 에서만 동작하며 배포 파일에는 들어가지 않습니다.
//
// 오류 화면을 보려면 주소 뒤에 오류 코드를 붙이세요.
//   http://localhost:5173/?mock=RATE_LIMITED

import { validateBirth } from "./src/validate.js";

const DELAY_MS = 1500;

// README 3장의 성공 응답 예시
const SUCCESS = {
  chart: {
    targetYear: 2027,
    targetGanji: "정미",
    pillars: { year: "기묘", month: "정축", day: "갑자", hour: "경오" },
  },
  reading: {
    overview:
      "갑자일주인 분에게 정미년의 키워드는 표현이에요. 혼자 다듬어 온 생각을 주변에 조금씩 보여 주세요.",
    career:
      "일이나 공부에서 배운 내용을 짧은 글로 정리해 보세요. 동료의 질문에서 다음 과제를 찾을 수 있어요.",
    wealth: "새로운 일을 시작할 때는 필요한 비용을 먼저 적어 보세요.",
    relationships: "가까운 사람에게 고마웠던 순간을 구체적으로 이야기해 보세요.",
    action: "이번 주에 아이디어 하나를 세 문장으로 적어 친구에게 보내 보세요.",
  },
};

// README 3장의 실패 응답 표
const ERRORS = {
  INVALID_INPUT: [400, "생년월일을 다시 확인해 주세요."],
  RATE_LIMITED: [429, "요청이 많습니다. 잠시 기다려 주세요."],
  INVALID_AI_RESPONSE: [502, "풀이를 완성하지 못했습니다. 다시 시도해 주세요."],
  INSUFFICIENT_EVIDENCE: [503, "풀이에 필요한 자료가 부족해 지금은 풀이하기 어렵습니다."],
  AI_UNAVAILABLE: [503, "풀이 서비스에 연결할 수 없습니다. 잠시 후 다시 시도해 주세요."],
  AI_TIMEOUT: [504, "풀이가 오래 걸려 중단했습니다. 다시 시도해 주세요."],
};

export function mockApi() {
  return {
    name: "mock-api",
    configureServer(server) {
      server.middlewares.use("/api/v1/fortunes", async (req, res) => {
        let body = "";
        for await (const chunk of req) body += chunk;
        await new Promise((resolve) => setTimeout(resolve, DELAY_MS));

        const send = (status, data) => {
          res.statusCode = status;
          res.setHeader("Content-Type", "application/json; charset=utf-8");
          res.setHeader("Cache-Control", "no-store");
          res.end(JSON.stringify(data));
        };
        const sendError = (status, code, field, message) =>
          send(status, { error: { code, field, message } });

        const pageUrl = new URL(req.headers.referer ?? "http://localhost");
        const code = pageUrl.searchParams.get("mock");
        if (ERRORS[code]) {
          const [status, message] = ERRORS[code];
          if (code === "RATE_LIMITED") res.setHeader("Retry-After", "5");
          return sendError(status, code, code === "INVALID_INPUT" ? "birthDate" : null, message);
        }

        let input = {};
        try {
          input = JSON.parse(body) ?? {};
        } catch {
          // 아래 검증에서 누락으로 처리됩니다
        }
        const problem = validateBirth(String(input.birthDate ?? ""), String(input.birthTime ?? ""))[0];
        if (problem) return sendError(400, "INVALID_INPUT", problem.field, problem.message);

        send(200, SUCCESS);
      });
    },
  };
}
