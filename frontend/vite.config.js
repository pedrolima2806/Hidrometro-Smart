import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    // Em desenvolvimento, tudo que começa com /api vai para o backend (FastAPI).
    proxy: {
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
