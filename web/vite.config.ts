import { ui } from "@risinghq/ui/vite";
import solid from "@solidjs/vite-plugin";
import { defineConfig } from "vite";

const proxy = { "/api": "http://localhost:8000" };

export default defineConfig({
  plugins: [solid(), ui({ context: "site" })],
  server: { proxy },
  preview: { proxy },
});
