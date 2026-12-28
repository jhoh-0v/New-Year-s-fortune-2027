import assert from "node:assert/strict";
import { once } from "node:events";
import { createServer } from "node:http";
import { test } from "node:test";
import { createServer as createViteServer } from "vite";
import viteConfig from "../vite.config.js";

test("개발 프록시는 접속한 IP만 백엔드로 전달한다", async (t) => {
  const backend = createServer((request, response) => {
    response.end(request.headers["x-forwarded-for"] ?? "");
  });
  backend.listen(0, "127.0.0.1");
  await once(backend, "listening");
  t.after(() => backend.close());

  // 실제 Vite 설정을 사용하되 테스트용 서버는 빈 포트에서 실행한다.
  const rule = viteConfig({ mode: "development" }).server.proxy["/api"];
  const vite = await createViteServer({
    configFile: false,
    server: {
      middlewareMode: true,
      watch: null,
      hmr: false,
      proxy: { "/api": { ...rule, target: `http://127.0.0.1:${backend.address().port}` } },
    },
  });
  t.after(() => vite.close());
  const frontend = createServer(vite.middlewares);
  frontend.listen(0, "127.0.0.1");
  await once(frontend, "listening");
  t.after(() => frontend.close());

  const url = `http://127.0.0.1:${frontend.address().port}/api/v1/fortunes`;
  for (const headers of [{}, { "X-Forwarded-For": "192.0.2.1" }]) {
    const response = await fetch(url, { method: "POST", headers });
    assert.equal(response.status, 200);
    assert.equal(await response.text(), "127.0.0.1");
  }
});
