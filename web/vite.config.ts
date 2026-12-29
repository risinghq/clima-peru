import { ui } from "@risinghq/ui/vite";
import solid from "@solidjs/vite-plugin";
import { defineConfig } from "vite";

// The build runs twice: once for the browser, and once for the Worker, which writes the same pages.
export default defineConfig(({ isSsrBuild }) => ({
  plugins: [solid({ ssr: true }), ui({ context: "site" })],
  // `mise run dev` serves the API there. The pattern leaves `/api` itself to the site.
  server: { proxy: { "^/api/": "http://localhost:8787" } },
  build: isSsrBuild
    ? // Cloudflare refuses an entry that exports anything besides its handler.
      { copyPublicDir: false, rolldownOptions: { preserveEntrySignatures: "strict" } }
    : // worker/pages.ts reads there which files each page needs.
      { manifest: "manifest.json" },
  // The Worker has no node_modules, so its file holds all it runs.
  ssr: {
    noExternal: true,
    resolve: { conditions: ["workerd", "worker", "module", "development|production"] },
  },
}));
