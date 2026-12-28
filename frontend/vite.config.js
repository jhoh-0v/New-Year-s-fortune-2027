import { defineConfig } from "vite";
import { mockApi } from "./mock-api.js";

export default defineConfig(({ mode }) => {
  const useMock = mode === "mock"; // npm run dev:mock 으로 실행했을 때

  return {
    plugins: useMock ? [mockApi()] : [],
    server: {
      port: 5173,
      strictPort: true,
      proxy: useMock ? {} : {
        "/api": {
          target: "http://127.0.0.1:8080",
          xfwd: true,
          // Vite가 직접 받은 연결의 주소만 사용합니다. xfwd는 기존 값에 덧붙입니다.
          bypass(req) {
            delete req.headers["x-forwarded-for"];
            delete req.headers["x-forwarded-proto"];
          },
        },
      },
    },
  };
});
