# backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app --port 8080 --reload
.venv\Scripts\python -m pytest
```

- API: `POST http://localhost:8080/api/v1/fortunes` (문서: `http://localhost:8080/docs`)
- `reading`은 AI 연동 전까지 입력과 무관한 예시 값이다.
