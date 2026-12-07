import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Dev server proxies the API and the generated sites to the studio (scripts/studio.sh, port 8766).
const target = process.env.SITE_API || 'http://127.0.0.1:8766'

export default defineConfig({
  plugins: [react()],
  server: {
    host: '127.0.0.1',
    port: 5173,
    proxy: { '/api': target, '/sites': target },
  },
  build: { outDir: 'dist', emptyOutDir: true },
})
