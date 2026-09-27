import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { VitePWA } from 'vite-plugin-pwa'

export default defineConfig({
  plugins: [react(), tailwindcss(), VitePWA({
    registerType: 'prompt', injectRegister: null,
    manifest: { name: 'MesaFlow', short_name: 'MesaFlow', lang: 'pt-BR', start_url: '/', display: 'standalone', theme_color: '#ba4e27', background_color: '#faf8f5', icons: [{src:'/icon-192.png',sizes:'192x192',type:'image/png'},{src:'/icon-512.png',sizes:'512x512',type:'image/png'},{src:'/icon-maskable.png',sizes:'512x512',type:'image/png',purpose:'maskable'}] },
    workbox: {
      globPatterns: ['**/*.{js,css,html,png,svg,woff2}'],
      navigateFallback: '/index.html', navigateFallbackDenylist: [/^\/api/],
      runtimeCaching: [{urlPattern: ({url}) => url.origin === self.location.origin && url.pathname === '/api/menu', handler: 'NetworkFirst', options: {cacheName:'mesaflow-public-menu',networkTimeoutSeconds:5,expiration:{maxEntries:1,maxAgeSeconds:86400},cacheableResponse:{statuses:[200]}}}]
    }
  })],
  server: {port:5173,proxy:{'/api':{target:'http://127.0.0.1:8000',changeOrigin:false}}},
  build: {rollupOptions:{output:{manualChunks:{react:['react','react-dom','react-router-dom'],forms:['react-hook-form','zod','@hookform/resolvers/zod'],query:['@tanstack/react-query']}}}}
})
