# 2027 신년운세 AI 서버

백엔드가 계산한 원국을 받아 **총운, 일·학업운, 재물운, 관계운, 이번 주에 할 일**을 쉬운 한국어로 돌려준다. [팀 API 규격](../README.md)의 내부 서비스이며 생년월일시를 입력받지 않는다.

> **총운**　올해는 배운 것을 말이나 글로 꺼내 일상에 써 보며 다음 배움을 찾을 수 있어요.
>
> **실천 제안**　이번 주에 새로 배운 팁 하나를 세 문장으로 적어 친구에게 보내 보세요.

위 두 문장은 [공통 예시 원국](example.json)으로 Jitda를 호출한 결과다. 풀이 문구는 호출마다 달라질 수 있다. 화면에는 팀 규격의 재미용 콘텐츠 안내를 함께 표시한다.

## 실행

Python 3.11 이상과 [uv](https://docs.astral.sh/uv/)를 사용한다. 저장소 루트에서 PowerShell로 실행한다.

```powershell
Set-Location ai
uv sync --frozen
if (!(Test-Path -LiteralPath .env)) { Copy-Item -LiteralPath .env.example -Destination .env }
```

실제 생성에는 `ai/.env`의 `JITDA_API_KEY`를 채운다. 백엔드 연동을 먼저 시험하려면 `FORTUNE_MODE=local`로 설정한다. 이 모드는 외부 요청 없이 검색된 원고를 조합한다. 기본값 `jitda`에서 키가 없거나 호출이 실패하면 오류를 반환한다. 설정 변경 후 서버를 재시작한다.

```powershell
uv run --frozen uvicorn fortune.main:app --host 127.0.0.1 --port 8000 --no-proxy-headers --no-access-log
```

두 번째 PowerShell에서 저장소 루트를 기준으로 실행한다. `jitda` 모드의 POST 한 건은 팀의 모델 사용량을 소모한다.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod -Uri http://127.0.0.1:8000/internal/v1/readings -Method Post -ContentType 'application/json; charset=utf-8' -InFile .\ai\example.json
```

macOS와 Linux에서도 같은 서버 명령을 쓰고, 저장소 루트에서 아래처럼 확인할 수 있다.

```bash
curl -sS http://127.0.0.1:8000/internal/v1/readings -H 'Content-Type: application/json' --data-binary @ai/example.json
```

## 백엔드 연동

- 백엔드의 `AI_BASE_URL`은 로컬에서 `http://127.0.0.1:8000`이다. `POST /internal/v1/readings`의 본문은 `chart` 객체 자체, 응답은 `reading` 객체 자체다. [요청 파일](example.json)과 [로컬 API 문서](http://127.0.0.1:8000/docs)를 참고한다.
- 대상은 숫자 `2027`과 문자열 `정미`로 고정한다. 기둥별로 육십갑자에 속하는지 검사한다. 생년월일시와 원국이 일치하는지 확인하는 일은 백엔드가 맡는다.
- `AI_INTERNAL_TOKEN`이 비어 있으면 같은 컴퓨터의 루프백 요청만 받는다. 다른 서버에 연결할 때는 이 값을 백엔드와 AI에 설정하고 백엔드에서 `Authorization: Bearer <AI_INTERNAL_TOKEN>`을 보낸다. Jitda 키와 다른 값을 쓴다. 외부에 포트를 공개하지 않고 사설망과 암호화된 연결을 사용한다. 브라우저의 `Origin`이 있는 요청은 거부한다.
- AI의 외부 요청 제한은 총 25초다. 백엔드는 30초 안에 응답을 기다린다. `GET /health`의 `ready`는 키 설정과 색인 로드 상태다. 이 경로는 Jitda에 접속하거나 키 유효성을 검사하지 않는다.
- [Jitda](https://jitda.io/)의 `jitda-chat` 모델에 [Chat Completions 형식](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create)으로 요청한다. [연동 코드](fortune/generator.py)는 모델 주소를 Jitda로 고정한다. 모델 변경 시 `JITDA_MODEL`로 지정한다. 원국과 선택한 자료가 외부 모델에 전달되므로 실제 배포 전에 제공사의 데이터 보관 조건을 확인한다.

| HTTP | 오류 코드 | 처리 |
| --- | --- | --- |
| 400 | `INVALID_INPUT` | 원국 형식, 연도, 추가 필드 확인 |
| 403 | `FORBIDDEN` | 호출 위치, 브라우저 요청 여부, 내부 토큰 확인 |
| 429 | `RATE_LIMITED` | `Retry-After` 초가 지난 후 재시도 |
| 502 | `INVALID_AI_RESPONSE` | 형식, 인용 근거, 가독성 검사 실패. 일부 결과도 표시하지 않음 |
| 503 | `INSUFFICIENT_EVIDENCE` | 필수 자료 누락. 모델 호출 중단 후 색인 확인 |
| 503 | `AI_UNAVAILABLE` | 키 설정, 모델명, 연결 상태 확인 |
| 504 | `AI_TIMEOUT` | 사용자에게 재시도 안내 |

오류 본문은 `error.code`, `error.message`, `error.field`를 사용한다. 내부 서비스는 생년월일 필드를 모르므로 `field`는 항상 `null`이다. 키나 요청·응답 본문은 기록하지 않는다.

## 어떤 자료를 검색하는가

자료 버전 `2027.1`은 직접 작성한 원고 101행을 네 분야로 나눈 **404개 검색 단위**와 총운에 연결한 실천 제안 60개로 구성된다. 아래 참고 자료는 용어와 대응 관계를 대조하는 데 사용했다. 외부 사이트의 풀이 원문을 색인하지 않는다.

| 원고 | 행 | 검색 기준과 참고 자료 |
| --- | ---: | --- |
| [일주별 생활 장면](data/days.tsv) | 60 | 일간과 일지의 본기를 기준으로 각기 다른 장면과 행동을 작성했다. [한국민족문화대백과사전의 사주 설명](https://encykorea.aks.ac.kr/Article/E0025957) |
| [정미년의 주제](data/annual.tsv) | 10 | 일간과 정화·미토의 본기 기토 사이의 관계를 대조했다. [2027년 일간별 대응표](https://sajutoy.com/blog/sinnyeon/ilgan-yearly-flow/) |
| [태어난 달의 계절](data/months.tsv) | 12 | 백엔드가 준 월지로 계절을 고른다. [지지와 계절](https://inta.do/saju/ganji/) |
| [원국과 정미년의 만남](data/patterns.tsv) | 9 | 천간합, 육합, 충, 해, 파, 삼합, 방합, 삼형, 미의 반복을 구분한다. [합·충·형·파·해 표](https://sajuclass.com/dict/hapchung/) |
| [십성별 보조 해석](data/roles.tsv) | 10 | 각 기둥의 천간과 지지 본기를 일간과 비교한다. [지장간과 본기](https://inta.do/saju/ganji/) |

1. [관계 계산](fortune/saju.py)은 정미년과 실제로 만나는 글자를 찾는다. 예를 들어 원국에 해와 묘가 모두 있을 때만 정미년의 미를 더해 해묘미를 적용한다. 합이 생겨도 오행이 바뀌었다고 단정하지 않는다.
2. [검색](fortune/retrieval.py)은 서버 시작 시 자료를 분야별로 나누고 출처·버전·주제·간지 태그와 함께 메모리에 색인한다. 정확히 맞는 태그로 후보를 좁힌 뒤 희소 벡터의 코사인 유사도로 순위를 정한다. 별도 임베딩 API나 외부 벡터 DB는 사용하지 않는다.
3. 분야마다 해당 일주와 정미년의 일간별 원고를 먼저 확보한다. 세 번째 자료는 월지, 일치하는 관계, 반복되는 십성 가운데 고른다. 가중치는 편집 기준이다. 기둥의 강약이나 특정 사건의 확률을 뜻하지 않는다.
4. [생성·검증](fortune/generator.py)은 모델이 인용한 ID를 분야별 검색 결과와 대조한다. 총운은 일주와 연간 풀이 두 근거를 모두 인용해야 한다. ID는 서버 안에서만 쓰고 응답에서는 제외한다. [문장 검사](fortune/models.py)는 분야별 최대 두 문장·100자, 행동은 한 문장·60자로 제한하고 한자와 주요 전문 용어, 일부 단정적 표현을 거른다.

### 자료 편집과 검증

`ai/data`의 표는 UTF-8 탭 구분 파일이다. 같은 표에서 `key`는 고유해야 한다. 원고 수정 시 [자료 버전](fortune/retrieval.py)도 올리고 서버를 재시작한다. CI와 로컬 테스트는 Jitda 키 없이 실행할 수 있다.

```powershell
# ai/에서 실행
uv run --frozen pytest -q
uv run --frozen ruff check .
uv run --frozen ruff format --check .
```

테스트는 육십갑자, 연간 대응표, 세 글자 관계의 성립 조건, 자료 검색 범위, 오류 응답과 가독성을 확인한다. 조합 검사는 합성 데이터로 진행한다. 인용 ID 검사는 문장과 근거가 의미까지 일치하는지 보증하지 않는다. 원고를 바꿀 때는 예시 풀이와 출처를 함께 읽어 본다. 이 버전의 범위는 2027년 한 해의 재미용 풀이이며 대운·용신·월별 사건은 다루지 않는다.
