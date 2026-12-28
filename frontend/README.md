# 프론트엔드

HTML, CSS, JavaScript와 [Vite](https://vite.dev)로 만들었습니다. 연동 규격은 최상위 `README.md`를 따릅니다.

## 실행

[Node.js](https://nodejs.org) LTS를 설치한 뒤 이 폴더에서 실행합니다.

```bash
npm ci
npm run dev:mock   # 백엔드 없이 예시 데이터로 실행
npm run dev        # 실제 백엔드(localhost:8080)와 연결
npm test           # 입력 검증과 Vite 프록시 테스트
npm run build      # 배포 파일을 dist/에 생성
```

브라우저에서 http://localhost:5173 을 엽니다.

실제 백엔드에 연결할 때는 [백엔드 개발 모드](../backend/README.md)를 사용합니다. 빌드 후에는 [통합 실행 및 Vercel 배포](../README.md#통합-실행)에 따라 같은 주소에서 화면과 `/api`를 제공합니다.

## 오류 화면 확인

`npm run dev:mock` 실행 중에 주소 뒤에 오류 코드를 붙이고 제출합니다.
예: http://localhost:5173/?mock=RATE_LIMITED

`INVALID_INPUT`, `RATE_LIMITED`, `INVALID_AI_RESPONSE`, `INSUFFICIENT_EVIDENCE`, `AI_UNAVAILABLE`, `AI_TIMEOUT`

## 파일

| 파일 | 역할 |
| --- | --- |
| `index.html` | 화면 뼈대와 문구 |
| `src/style.css` | 디자인 |
| `src/main.js` | 제출, 로딩, 오류, 화면 전환 |
| `src/validate.js` | 입력 검증 |
| `src/api.js` | 백엔드 호출과 응답 확인 |
| `src/result.js` | 결과 표시 |
| `mock-api.js` | 개발용 가짜 API |
