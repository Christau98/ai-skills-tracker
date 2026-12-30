import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  // Relative paths: GitHub Pages serves the site under /<repo name>/, not at the root.
  base: './',
  plugins: [react(), tailwindcss()],
})
