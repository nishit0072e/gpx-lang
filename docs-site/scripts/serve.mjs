#!/usr/bin/env node
// Zero-dependency static server for the exported GPX docs (docs-site/out).
// Usage: node scripts/serve.mjs [directory] [--port 8080] [--open]

import http from 'node:http'
import fs from 'node:fs'
import path from 'node:path'
import { exec } from 'node:child_process'

const args = process.argv.slice(2)
let rootDir = 'out'
let port = Number(process.env.PORT || 8080)
let openBrowser = false

for (let i = 0; i < args.length; i += 1) {
  const arg = args[i]
  if (arg === '--port' || arg === '-p') {
    port = Number(args[i + 1])
    i += 1
  } else if (arg === '--open' || arg === '-o') {
    openBrowser = true
  } else if (!arg.startsWith('-')) {
    rootDir = arg
  }
}

const root = path.resolve(process.cwd(), rootDir)

const mimeTypes = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.gif': 'image/gif',
  '.webp': 'image/webp',
  '.avif': 'image/avif',
  '.ico': 'image/x-icon',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
  '.ttf': 'font/ttf',
  '.otf': 'font/otf',
  '.txt': 'text/plain; charset=utf-8',
  '.map': 'application/json; charset=utf-8',
  '.wasm': 'application/wasm',
}

function sendFile(res, filePath, statusCode = 200) {
  const ext = path.extname(filePath).toLowerCase()
  const type = mimeTypes[ext] || 'application/octet-stream'
  fs.readFile(filePath, (error, data) => {
    if (error) {
      res.writeHead(500, { 'Content-Type': 'text/plain; charset=utf-8' })
      res.end('Internal server error')
      return
    }
    res.writeHead(statusCode, {
      'Content-Type': type,
      'Cache-Control': ext === '.html' ? 'no-cache' : 'public, max-age=3600',
    })
    res.end(data)
  })
}

function resolvePath(urlPath) {
  const decoded = decodeURIComponent(urlPath.split('?')[0].split('#')[0])
  const safePath = path.normalize(decoded).replace(/^(\.\.[/\\])+/, '')
  let filePath = path.join(root, safePath)

  if (!filePath.startsWith(root)) return null

  if (fs.existsSync(filePath) && fs.statSync(filePath).isDirectory()) {
    return path.join(filePath, 'index.html')
  }

  if (!path.extname(filePath)) {
    const withHtml = `${filePath}.html`
    if (fs.existsSync(withHtml)) return withHtml
    const withIndex = path.join(filePath, 'index.html')
    if (fs.existsSync(withIndex)) return withIndex
  }

  return filePath
}

if (!fs.existsSync(root)) {
  console.error(`\n  Docs build not found: ${root}`)
  console.error('  Run "npm run build" first, or use "gpx doc --serve".\n')
  process.exit(1)
}

const server = http.createServer((req, res) => {
  const filePath = resolvePath(req.url || '/')

  if (!filePath) {
    res.writeHead(403, { 'Content-Type': 'text/plain; charset=utf-8' })
    res.end('Forbidden')
    return
  }

  if (fs.existsSync(filePath) && fs.statSync(filePath).isFile()) {
    sendFile(res, filePath)
    return
  }

  const notFound = path.join(root, '404.html')
  if (fs.existsSync(notFound)) {
    sendFile(res, notFound, 404)
  } else {
    res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' })
    res.end('Not found')
  }
})

server.on('error', (error) => {
  if (error.code === 'EADDRINUSE') {
    console.error(`\n  Port ${port} is already in use. Try: node scripts/serve.mjs --port ${port + 1}\n`)
  } else {
    console.error(error)
  }
  process.exit(1)
})

server.listen(port, '127.0.0.1', () => {
  const url = `http://127.0.0.1:${port}/`
  console.log(`\n  GPX documentation: ${url}\n  Press Ctrl+C to stop.\n`)
  if (openBrowser) {
    const platform = process.platform
    const command =
      platform === 'win32' ? `start "" "${url}"` : platform === 'darwin' ? `open "${url}"` : `xdg-open "${url}"`
    exec(command, () => {})
  }
})
