// 입력 검증 규칙 (README 3장). 화면과 분리해 두어 npm test로 확인할 수 있습니다.

const MIN_DATE = "1901-01-01";

// 숫자만 입력해도 되도록 바꿔 줍니다: 20000107 -> 2000-01-07
export function normalizeDate(text) {
  return text.trim().replace(/^(\d{4})(\d{2})(\d{2})$/, "$1-$2-$3");
}

// 1230 -> 12:30
export function normalizeTime(text) {
  return text.trim().replace(/^(\d{2})(\d{2})$/, "$1:$2");
}

// 달력에 실제로 있는 날짜인지 확인합니다. 2001-02-29는 3월 1일로 바뀌므로 걸러집니다
function isRealDate(text) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(text)) return false;
  const date = new Date(text + "T00:00:00Z");
  return !Number.isNaN(date.getTime()) && date.toISOString().startsWith(text);
}

// 문제 목록을 돌려줍니다. 빈 배열이면 통과입니다
export function validateBirth(birthDate, birthTime, now = Date.now()) {
  const problems = [];
  const add = (field, message) => problems.push({ field, message });

  if (!birthDate) add("birthDate", "생년월일을 입력해 주세요.");
  else if (!isRealDate(birthDate)) add("birthDate", "달력에 있는 날짜를 2000-01-07처럼 입력해 주세요.");
  else if (birthDate < MIN_DATE) add("birthDate", "1901년 1월 1일 이후의 날짜를 입력해 주세요.");

  if (!birthTime) add("birthTime", "태어난 시각을 입력해 주세요.");
  else if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(birthTime))
    add("birthTime", "00:00부터 23:59 사이의 시각을 입력해 주세요.");

  // 사용자의 컴퓨터 시간대와 상관없이 한국 표준시로 비교합니다
  if (problems.length === 0 && Date.parse(`${birthDate}T${birthTime}:00+09:00`) > now) {
    const todayInKorea = new Date(now + 9 * 60 * 60 * 1000).toISOString().slice(0, 10);
    add(birthDate > todayInKorea ? "birthDate" : "birthTime", "현재보다 미래인 시각은 입력할 수 없습니다.");
  }
  return problems;
}
