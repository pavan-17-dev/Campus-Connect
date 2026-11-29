import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
  },
  // Unit tests (npm test). Components run against the built-in sample data,
  // so these tests need no backend.
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: './src/test/setup.js',
    include: ['src/**/*.test.{js,jsx}'],
    env: { VITE_USE_API: 'false' },
    css: false,
  },
});
