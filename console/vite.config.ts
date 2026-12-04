import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// One self-contained ESM bundle served by the Python process at /static/liquid/.
// React, glisse and every style are inlined so the console makes no third-party
// requests. The filename is stable so studio/static/index.html can pin it.
export default defineConfig({
  plugins: [react()],
  base: "/static/liquid/",
  // glisse's ESM reads process.env.NODE_ENV at runtime; a browser bundle has no
  // process object, so pin it at build time.
  define: {
    "process.env.NODE_ENV": JSON.stringify("production"),
    "process.env": "{}",
  },
  build: {
    outDir: "../studio/static/liquid",
    emptyOutDir: true,
    target: "es2020",
    sourcemap: false,
    minify: "esbuild",
    lib: {
      entry: "src/main.tsx",
      formats: ["es"],
      fileName: () => "lg-console.js",
    },
    rollupOptions: {
      output: {
        entryFileNames: "lg-console.js",
        inlineDynamicImports: true,
      },
    },
  },
});
