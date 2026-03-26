import { defineConfig } from "vite"
import react from "@vitejs/plugin-react"

export default defineConfig({
  plugins: [react()],
  css: {
    // Force an empty PostCSS config so Vite doesn't search the filesystem
    postcss: {}
  },
  build: { outDir: "dist" }
})
