import { ui } from "@risinghq/ui/vite";
import solid from "@solidjs/vite-plugin";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [solid(), ui({ context: "site" })],
  // `mise run dev` serves the API there. The pattern leaves `/api` itself to the site.
  server: { proxy: { "^/api/": "http://localhost:8787" } },
  // worker/pages.ts reads there which files each page needs.
  build: { manifest: "manifest.json" },
});
