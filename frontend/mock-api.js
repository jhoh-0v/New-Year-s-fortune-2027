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
      "태어난 날을 나타내는 갑자일주는 겨울 물가에 뿌리내린 큰 나무에 비유해요. ‘자’의 물이 ‘갑’의 나무를 키우듯, 보고 들은 것을 오래 품고 자기 생각으로 키워 가는 모습이에요. 2027년은 정미년으로, 태어난 달 ‘정축’의 첫 글자 ‘정’이 다시 나타나요. ‘정’은 작게 타오르는 불이에요. 나무가 불을 밝히듯, 내 안에 쌓아 둔 지식이 말과 글로 드러날 때 쓰임을 찾는 해로 읽어요.\n\n평소에는 궁금한 것을 혼자 오래 익힌 뒤에야 꺼내셨다면, 올해는 누군가의 질문에 알고 있는 요령을 먼저 건네며 실력을 확인하게 돼요. 내겐 익숙한 설명이 상대의 시간을 아껴 주지만, 말로 풀다 보면 내가 잘 아는 부분과 아직 빈틈인 부분도 함께 드러나요. 지식을 나누는 일이 다음에 무엇을 익힐지 구체적으로 정해 줘요.",
    career:
      "태어난 달 ‘정축’의 ‘축’은 겨울 끝에 힘을 모으는 때예요. 올해의 ‘미’는 여름 끝이라 서로 계절이 정반대죠. 그래서 차분히 준비해 온 일을 예상보다 일찍 보여 주거나 순서를 바꿀 수 있다고 풀어요. 나를 뜻하는 ‘갑’이 올해의 불을 만나면, 일에서 눈에 띄는 건 익숙한 절차에 의문을 품고 더 나은 방법을 설명하는 능력이에요.\n\n만약 다음 달 마칠 자료를 내일 먼저 보여 달라는 요청을 받으면, 덜 끝난 부분부터 감추고 싶을 수 있어요. 그래도 가장 자신 있는 한 쪽을 먼저 설명하면, 불편하게 여긴 절차를 고칠 제안까지 자연스럽게 나와요. 예상 밖의 질문이 남은 작업의 우선순위를 바꿀 수 있으니, 핵심을 짚어 설명하는 게 중요해요.",
    wealth:
      "태어난 날의 ‘갑’은 나무예요. 나무가 땅에 뿌리를 뻗듯, ‘갑’에게 정미년의 ‘미’가 품은 흙은 내 손으로 관리하고 조금씩 키울 수 있는 돈을 뜻해요. 태어난 해 ‘기묘’에도 같은 흙이 있어 평소 돈을 다루던 습관이 더 선명해져요. 태어난 시각을 나타내는 ‘경오’의 ‘오’와 올해의 ‘미’는 서로 짝을 이루는 글자예요. 그래서 여럿이 함께 만든 성과를 어떤 기준으로 나눌지도 중요해져요.\n\n함께 작은 수업을 열고 수입을 반씩 나누기로 했다면, 한쪽이 재료비를 내고 준비 시간도 더 쓴 뒤 총액만 보고 똑같이 나눌 수 있어요. 그러면 실제로 남는 보상은 다르게 느껴져 다음 협업의 부담이 커질 수 있죠. 나누기 전에 누가 비용과 준비를 맡았는지 확인해야 공정한 몫을 정할 수 있어요.",
    relationships:
      "가까운 관계를 볼 때는 태어난 날 ‘갑자’의 두 번째 글자를 살펴요. ‘자’는 한겨울의 물이고 올해의 ‘미’는 늦여름의 흙이에요. 물이 흙에 소리 없이 스며들듯, 이 둘의 엇갈림은 겉으로 드러나지 않는 서운함으로 풀이해요. 올해는 ‘갑’의 나무가 ‘정’의 불을 키우는 모양이라, 마음속에 있던 말이 평소보다 빨리 입 밖으로 나오기 쉬워요.\n\n친구와 주말에 보자고 했을 때, 나는 약속으로 받아들여 시간을 비워 두고 상대는 아직 제안이라고 여길 수 있어요. 말하지 않은 기대가 쌓이면 별일 아닌 답장 지연도 서운해지지만, 서로의 뜻을 확인하면 오해를 줄일 수 있어요. “토요일을 비워 두고 싶은데, 그날로 정할까?”라고 물으면 기다리는 마음을 부담 없이 전할 수 있어요.",
    action:
      "이번 주에 새로 배운 요령 하나를 세 문장으로 적어 친구에게 보내 보세요. 답을 받은 뒤 상대가 무엇을 궁금해했는지 확인하면, 내 설명의 강점과 다음에 보완할 점이 보일 거예요.",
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
