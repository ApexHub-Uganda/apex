import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'path';
import fs from 'fs';
import { createReadStream } from 'fs';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

function privacySitePreview() {
  const siteRoot = path.resolve(__dirname, '../privacy_policy');
  const contentTypes = { '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp' };
  const serve = (req, res, next) => {
    let pathname;
    try { pathname = decodeURIComponent(new URL(req.url, 'http://vite.local').pathname); }
    catch { return next(); }
    if (!pathname.startsWith('/privacy_policy/')) return next();
    const requested = pathname.slice('/privacy_policy/'.length) || 'index.html';
    const target = path.resolve(siteRoot, requested);
    if (target !== siteRoot && !target.startsWith(`${siteRoot}${path.sep}`)) {
      res.statusCode = 400;
      return res.end('Invalid path');
    }
    let file = target;
    try { if (fs.statSync(file).isDirectory()) file = path.join(file, 'index.html'); }
    catch { return next(); }
    if (!fs.existsSync(file) || !fs.statSync(file).isFile()) return next();
    res.setHeader('Content-Type', contentTypes[path.extname(file).toLowerCase()] || 'application/octet-stream');
    createReadStream(file).on('error', next).pipe(res);
  };
  return {
    name: 'apex-privacy-site-preview',
    configureServer(server) { server.middlewares.use(serve); },
    configurePreviewServer(server) { server.middlewares.use(serve); },
  };
}

const resolveDevApiProxy = (env) => {
  if (env.VITE_DEV_API_PROXY) {
    return env.VITE_DEV_API_PROXY.replace(/\/$/, '');
  }

  const configured = env.VITE_API_BASE_URL || '';
  if (configured.startsWith('http://') || configured.startsWith('https://')) {
    return configured.replace(/\/api\/v1\/?$/, '').replace(/\/$/, '') || 'http://localhost:8000';
  }

  return 'http://localhost:8000';
};

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');
  const apiTarget = resolveDevApiProxy(env);

  return {
    plugins: [react(), privacySitePreview()],
    resolve: {
      alias: {
        '@': path.resolve(__dirname, './src'),
      },
    },
    server: {
      port: 3000,
      host: true,
      allowedHosts: ['.ngrok-free.dev', '.ngrok.io', 'localhost'],
      proxy: {
        '/api': {
          target: apiTarget,
          changeOrigin: true,
          secure: false,
        },
        '/media': {
          target: apiTarget,
          changeOrigin: true,
          secure: false,
        },
      },
    },
    build: {
      outDir: 'dist',
      sourcemap: false,
      rollupOptions: {
        output: {
          manualChunks: {
            vendor: ['react', 'react-dom', 'react-router-dom'],
            charts: ['chart.js', 'react-chartjs-2'],
            motion: ['framer-motion'],
            sweetalert: ['sweetalert2'],
          },
        },
      },
    },
  };
});
