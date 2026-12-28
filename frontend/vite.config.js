import { defineConfig } from "vite";
import { mockApi } from "./mock-api.js";

export default defineConfig(({ mode }) => {
  const useMock = mode === "mock"; // npm run dev:mock 으로 실행했을 때

  return {
    plugins: useMock ? [mockApi()] : [],
    server: {
      port: 5173,
      strictPort: true,
      // 브라우저의 /api 요청을 백엔드로 전달합니다
      proxy: useMock ? {} : { "/api": "http://localhost:8080" },
    },
  };
});
