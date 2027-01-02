import fs from 'node:fs'
import path from 'node:path'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

const MIME_TYPES = {
  '.json': 'application/json; charset=utf-8',
  '.xml': 'application/xml; charset=utf-8',
}

function syncDataPlugin() {
  const dataRoot = path.resolve(process.cwd(), 'data')
  let outDir = path.resolve(process.cwd(), 'dist')
  let baseUrl = '/'

  return {
    name: 'sync-inspiration-data',
    configResolved(config) {
      outDir = path.resolve(config.root, config.build.outDir)
      baseUrl = config.base.endsWith('/') ? config.base : `${config.base}/`
    },
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        if (!req.url) return next()
        const cleanUrl = req.url.split('?')[0]
        let relPath = null

        if (cleanUrl.startsWith(`${baseUrl}data/`)) {
          relPath = cleanUrl.slice(`${baseUrl}data/`.length)
        } else if (cleanUrl.startsWith('/data/')) {
          relPath = cleanUrl.slice('/data/'.length)
        }

        if (!relPath) return next()

        const resolved = path.resolve(dataRoot, relPath)
        if (
          !resolved.startsWith(dataRoot + path.sep) ||
          !fs.existsSync(resolved) ||
          fs.statSync(resolved).isDirectory()
        ) {
          return next()
        }

        const ext = path.extname(resolved)
        res.setHeader('Content-Type', MIME_TYPES[ext] || 'application/octet-stream')
        res.setHeader('Cache-Control', 'no-cache')
        fs.createReadStream(resolved).pipe(res)
      })
    },
    closeBundle() {
      if (!fs.existsSync(dataRoot)) return
      const targetDir = path.join(outDir, 'data')
      fs.rmSync(targetDir, { recursive: true, force: true })
      fs.cpSync(dataRoot, targetDir, { recursive: true })
    },
  }
}

export default defineConfig({
  plugins: [vue(), syncDataPlugin()],
  base: '/Daily-Inspiration/',
  build: {
    outDir: 'dist',
    assetsDir: 'assets',
  },
})
