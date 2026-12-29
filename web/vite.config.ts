import react from '@vitejs/plugin-react';
import { VitePWA } from 'vite-plugin-pwa';
import { viteSingleFile } from 'vite-plugin-singlefile';
import { defineConfig } from 'vitest/config';

const SERVER = 'http://127.0.0.1:8000';

// `vite build --mode onefile` packs everything into one HTML file, for sharing a preview.
export default defineConfig(({ mode }) => {
  const oneFile = mode === 'onefile';
  return {
    plugins: [
      react(),
      oneFile
        ? viteSingleFile()
        : VitePWA({
            registerType: 'autoUpdate',
            includeAssets: ['icon.svg', 'apple-touch-icon.png'],
            workbox: {
              globPatterns: ['**/*.{js,css,html,svg,png,woff2}'],
              navigateFallbackDenylist: [/^\/(docs|health|classes)/],
            },
            manifest: {
              name: 'CropXphere',
              short_name: 'CropXphere',
              description: 'Check a leaf photo for disease and see reviewed advice.',
              theme_color: '#1F6B45',
              background_color: '#F5F7F4',
              display: 'standalone',
              start_url: '.',
              icons: [
                { src: 'icon-192.png', sizes: '192x192', type: 'image/png' },
                { src: 'icon-512.png', sizes: '512x512', type: 'image/png' },
                { src: 'icon-maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
              ],
            },
          }),
    ],
    build: oneFile ? { outDir: 'dist-preview', copyPublicDir: false } : {},
    // `npm run dev` passes these addresses on to the server started with `python start.py`.
    server: { proxy: { '/health': SERVER, '/classes': SERVER, '/predict': SERVER } },
    test: { environment: 'jsdom', env: { VITE_NO_SERVER: '1' }, include: ['tests/**/*.test.{ts,tsx}'] },
  };
});
