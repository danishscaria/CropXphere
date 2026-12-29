import react from '@vitejs/plugin-react';
import { VitePWA } from 'vite-plugin-pwa';
import { viteSingleFile } from 'vite-plugin-singlefile';
import { defineConfig } from 'vitest/config';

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
            workbox: { globPatterns: ['**/*.{js,css,html,svg,png,woff2}'] },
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
    test: { environment: 'jsdom', include: ['tests/**/*.test.{ts,tsx}'] },
  };
});
