"""실행 중인 서버에 요청 한 건 보내기: python try.py 2000-01-07 12:30"""

import sys

import httpx

if len(sys.argv) != 3:
    sys.exit("사용법: python try.py 2000-01-07 12:30")

payload = {"birthDate": sys.argv[1], "birthTime": sys.argv[2]}
try:
    res = httpx.post("http://localhost:8080/api/v1/fortunes", json=payload, timeout=35)
except httpx.ConnectError:
    sys.exit("서버에 연결할 수 없습니다. 다른 창에서 서버를 먼저 켜세요.")

body = res.json()
print(res.status_code)
if res.status_code == 200:
    p = body["chart"]["pillars"]
    print(f"연주 {p['year']} / 월주 {p['month']} / 일주 {p['day']} / 시주 {p['hour']}")
    for name, text in body["reading"].items():
        print(f"{name}: {text}")
else:
    print(body)
