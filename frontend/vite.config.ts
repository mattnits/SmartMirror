import react from '@vitejs/plugin-react';
import { readFileSync } from 'node:fs';
import { defineConfig } from 'vitest/config';

const certFile = process.env.SMART_MIRROR_TLS_CERT;
const keyFile = process.env.SMART_MIRROR_TLS_KEY;

if (Boolean(certFile) !== Boolean(keyFile)) {
    throw new Error('Set both SMART_MIRROR_TLS_CERT and SMART_MIRROR_TLS_KEY');
}
// https://vite.dev/config/
export default defineConfig({
    plugins: [react()],
    server: {
        host: '127.0.0.1',
        port: 5173,
        strictPort: true,
        https:
            certFile && keyFile
                ? {
                      cert: readFileSync(certFile),
                      key: readFileSync(keyFile),
                  }
                : undefined,
        proxy: {
            '/api': {
                target: process.env.SMART_MIRROR_BACKEND_URL ?? 'http://127.0.0.1:8000',
                ws: true,
            },
        },
    },
    test: {
        environment: 'jsdom',
        coverage: {
            provider: 'v8',
            include: ['src/**/*.{ts,tsx}'],
            exclude: ['src/**/*.test.{ts,tsx}'],
        },
    },
});
