import { ui } from "@risinghq/ui/vite";
import solid from "@solidjs/vite-plugin";
import { defineConfig } from "vite";

const API = process.env.CLIMA_API ?? "http://localhost:8000";

export default defineConfig({
  plugins: [solid(), ui({ context: "site" })],
  server: { proxy: { "/api": API } },
  preview: { proxy: { "/api": API } },
});
