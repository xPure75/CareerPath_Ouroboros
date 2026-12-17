import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// `npm run dev` serves the site on :5173 and forwards /api to FastAPI on :8000.
// `npm run build` writes web/dist/, which FastAPI serves at /.
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
  build: { outDir: "dist", emptyOutDir: true },
});
