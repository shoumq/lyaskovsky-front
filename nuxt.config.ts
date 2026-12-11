import { resolve } from 'node:path'
import services from './app/data/services.json'

const servicePaths = Object.keys(services).map(slug => `/services/${slug}`)

export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  devServer: { host: '127.0.0.1', port: 4173 },
  $development: {
    nitro: {
      devProxy: {
        '/api/cabinet': { target: (process.env.CABINET_API_ORIGIN || 'http://127.0.0.1:8080') + '/api/cabinet', changeOrigin: false },
        ...(process.env.LY_API_DEV_PROXY === 'true' ? { '/api': { target: 'http://127.0.0.1:8080/api', changeOrigin: false } } : {})
      }
    }
  },
  debug: false,
  devtools: { enabled: false },
  css: ['~/assets/styles.css'],
  app: {
    head: {
      htmlAttrs: { lang: 'ru' },
      meta: [{ name: 'theme-color', content: '#ffffff' }],
      link: [
        { rel: 'icon', type: 'image/png', sizes: '64x64', href: '/assets/favicon-lyaskovsky.png' },
        { rel: 'preload', as: 'font', type: 'font/woff2', href: '/fonts/onest-variable.woff2', crossorigin: 'anonymous' }
      ]
    }
  },
  experimental: { payloadExtraction: false },
  $production: { nitro: { output: { publicDir: resolve('dist') } } },
  routeRules: Object.fromEntries(servicePaths.map(path => [
    `${path}.html`, { redirect: { to: path, statusCode: 301 } }
  ])),
  nitro: {
    prerender: {
      routes: [...servicePaths, ...servicePaths.map(path => `${path}.html`)],
      ignore: ['/privacy.html', '/consent.html']
    }
  }
})
