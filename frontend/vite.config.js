import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';

// On Vercel the app must be told where the Django API lives. Without it, every request
// goes to the Vercel site itself, which can only answer with web pages (errors like
// "405" and "Could not load products"). Stop the build with a clear message instead.
function checkVercelApiUrl(env) {
  if (!process.env.VERCEL || env.VITE_USE_API === 'false') return;
  const url = (env.VITE_API_BASE_URL || '').trim();
  const help =
    'In Vercel → Settings → Environment Variables, set VITE_API_BASE_URL to your Render address ' +
    'ending in /api (e.g. https://campus-connect-api.onrender.com/api), then redeploy.';
  if (!url) throw new Error(`VITE_API_BASE_URL is not set. ${help}`);
  if (!/^https?:\/\/[^/\s]+\/api\/?$/.test(url)) {
    throw new Error(`VITE_API_BASE_URL is "${url}", which is not a server address ending in /api. ${help}`);
  }
}

export default defineConfig(({ command, mode }) => {
  if (command === 'build') checkVercelApiUrl(loadEnv(mode, process.cwd(), 'VITE_'));
  return {
    plugins: [react()],
    server: {
      port: 5173,
      // Forward API and uploaded-image requests to Django (python manage.py runserver),
      // so the browser only talks to one address and no CORS setup is needed locally.
      proxy: {
        '/api': 'http://localhost:8000',
        '/media': 'http://localhost:8000',
      },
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
  };
});
