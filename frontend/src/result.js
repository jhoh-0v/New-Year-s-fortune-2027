// 응답을 결과 화면에 배치합니다. 사주 계산은 하지 않고 받은 글자를 그대로 표시합니다.

// 글자마다 [한자, 색 이름]
const STEMS = {
  갑: ["甲", "wood"], 을: ["乙", "wood"], 병: ["丙", "fire"], 정: ["丁", "fire"], 무: ["戊", "earth"],
  기: ["己", "earth"], 경: ["庚", "metal"], 신: ["辛", "metal"], 임: ["壬", "water"], 계: ["癸", "water"],
};
const BRANCHES = {
  자: ["子", "water"], 축: ["丑", "earth"], 인: ["寅", "wood"], 묘: ["卯", "wood"],
  진: ["辰", "earth"], 사: ["巳", "fire"], 오: ["午", "fire"], 미: ["未", "earth"],
  신: ["申", "metal"], 유: ["酉", "metal"], 술: ["戌", "earth"], 해: ["亥", "water"],
};

const PILLARS = [["year", "연주"], ["month", "월주"], ["day", "일주"], ["hour", "시주"]];
const READINGS = [
  ["overview", "총운"],
  ["career", "일·학업운"],
  ["wealth", "재물운"],
  ["relationships", "관계운"],
  ["action", "실천 제안"],
];

// textContent를 쓰므로 응답에 HTML이 섞여 있어도 글자로만 표시됩니다
function make(tag, className, text = "") {
  const element = document.createElement(tag);
  element.className = className;
  element.textContent = text;
  return element;
}

function makeLetter(korean, table) {
  const [hanja, color] = table[korean];
  const box = make("div", `letter ${color}`);
  const hanjaText = make("span", "hanja", hanja);
  hanjaText.lang = "zh-Hant";
  hanjaText.ariaHidden = "true";
  box.append(hanjaText, make("span", "korean", korean));
  return box;
}

export function renderResult({ chart, reading }) {
  document.getElementById("result-title").textContent =
    `${chart.targetYear}년 ${chart.targetGanji}년 풀이`;

  document.getElementById("pillars").replaceChildren(
    ...PILLARS.map(([key, title]) => {
      const [stem, branch] = chart.pillars[key];
      const column = make("div", "pillar");
      column.append(make("h3", "", title), makeLetter(stem, STEMS), makeLetter(branch, BRANCHES));
      return column;
    }),
  );

  document.getElementById("reading").replaceChildren(
    ...READINGS.map(([key, title]) => {
      const section = make("section", `reading-item ${key}`);
      // 운세는 빈 줄로 나뉜 두 문단(사주 근거, 생활 사례)으로 옵니다
      const paragraphs = reading[key].trim().split(/\n\s*\n/);
      section.append(make("h2", "", title), ...paragraphs.map((text) => make("p", "", text)));
      return section;
    }),
  );
}
