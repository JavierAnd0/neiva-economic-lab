import { defineConfig, Plugin } from "vite";
import react from "@vitejs/plugin-react";

function openGraphUrlPlugin(): Plugin {
  return {
    name: "open-graph-url-plugin",
    transformIndexHtml(html) {
      const rawSiteUrl = (process.env.VITE_SITE_URL ?? "").trim().replace(/\/+$/, "");
      const ogImageUrl = rawSiteUrl ? `${rawSiteUrl}/og-image.png` : "./og-image.png";
      let out = html.replace(/__OG_IMAGE_URL__/g, ogImageUrl);
      if (rawSiteUrl) {
        out = out.replace(/__OG_SITE_URL__/g, `${rawSiteUrl}/`);
      } else {
        out = out.replace(/\s*<meta property="og:url" content="__OG_SITE_URL__" \/>\n?/, "\n");
      }
      return out;
    },
  };
}

export default defineConfig({
  base: "./",
  plugins: [react(), openGraphUrlPlugin()],
  build: {
    outDir: "dist",
    sourcemap: false,
  },
});
