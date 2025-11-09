import { defineConfig } from 'vite'

// Proxy frontend /api/* requests to the backend during development.
// This lets the frontend use fetch('/api/upload') while the backend
// runs on http://127.0.0.1:8000
export default defineConfig({
    server: {
        proxy: {
            '/api': {
                target: 'http://127.0.0.1:8000',
                changeOrigin: true,
                secure: false,
                rewrite: (path) => path.replace(/^\/api/, ''),
            },
        },
    },
})
