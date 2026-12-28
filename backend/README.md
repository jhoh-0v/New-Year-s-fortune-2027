# backend

Python 3.11 이상이 필요하다. 팀 기준은 Python 3.12다. 아래 개발 모드는 저장소 루트의 `.python-version`을 읽는 uv를 사용한다. 프론트 빌드 결과까지 함께 제공하려면 [통합 실행](../README.md#통합-실행)을 따른다.

```powershell
Set-Location backend
uv venv --python 3.12
uv pip install -r requirements.txt
.venv\Scripts\python -m pytest
$env:SERVE_FRONTEND = "0"
.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8080 --reload --proxy-headers --forwarded-allow-ips 127.0.0.1 --no-access-log
```

- API: `POST http://localhost:8080/api/v1/fortunes` (문서: `http://localhost:8080/docs`)
- AI 서버 주소는 환경 변수 `AI_BASE_URL`(기본 `http://127.0.0.1:8000`). AI 서버가 없으면 `503 AI_UNAVAILABLE`.
- AI 서버가 준비되기 전에는 다른 창에서 가짜 서버를 켠다.

```powershell
.venv\Scripts\python -m uvicorn fake_ai:app --port 8000
```

- 오류 화면 확인: 가짜 서버를 켜기 전에 `$env:FAKE_AI_MODE="insufficient"` (`invalid`, `down`, `slow`, `ok`)

## 실제 AI 서버와 연결

`ai/` 폴더의 실행법은 [AI README](../ai/README.md)를 따른다. API 키 없이 연동만 확인할 때는 `FORTUNE_MODE=local`로 켠다. 가짜 서버는 끄고 실행한다.

AI 서버를 다른 컴퓨터에 두면 양쪽에 같은 `AI_INTERNAL_TOKEN` 환경 변수를 설정한다.

## 호출량 제한과 로그

- IP당 1분에 5회(`RATE_LIMIT_PER_MINUTE`로 변경). 넘으면 `429 RATE_LIMITED`와 `Retry-After`. 입력 오류는 세지 않는다.
- 제한 기록은 메모리에 있어 서버를 다시 켜면 초기화되고, 프로세스를 여러 개 띄우면 각각 따로 센다.
- 개발 모드에서는 Vite가 전달한 `X-Forwarded-For`를 사용한다. 위 실행 명령은 로컬 프록시만 신뢰한다. Vercel 함수에서는 플랫폼이 설정한 `X-Vercel-Forwarded-For`를 사용한다.
- 로그에는 요청 ID, 상태, 처리 시간, 오류 코드만 남긴다. 예상하지 못한 오류는 `500 INTERNAL_ERROR`(팀 규격에 없는 코드).
- 모든 응답에 `Cache-Control: no-store`를 붙인다.

## 구현 과정

| 단계 | 내용 | 주요 파일 |
| --- | --- | --- |
| 1. 뼈대 | FastAPI로 `POST /api/v1/fortunes` 구성 | `app/main.py`, `app/schemas.py` |
| 2. 입력 검증 | 날짜·시각 형식, 1901년 이후, 미래 시각 거절, `INVALID_INPUT` 오류 | `app/validation.py` |
| 3. 사주 계산 | `lunar-python`으로 네 기둥 계산 후 한글 변환 | `app/chart.py` |
| 4. AI 연동 | `chart`를 AI 서버에 전달, 응답 검증, 전체 30초 제한, 오류 4종 처리 | `app/ai_client.py`, `fake_ai.py` |
| 5. 보호 | 호출량 제한, `no-store`, 개인정보 없는 로그 | `app/rate_limit.py`, `app/observability.py` |

### 라이브러리 보정

- `lunar-python`의 절입 시각은 중국 표준시 기준이라, 연주·월주는 한국 시각에서 1시간을 빼고 계산한다.
- 라이브러리는 23시대 시주에 다음 날 일간을 쓰므로, 프로젝트 규격(해당 날짜의 일간)대로 시주를 직접 계산한다.

### 남은 일

- [ ] 테스트에 쓴 절입 시각을 한국천문연구원 자료와 대조
