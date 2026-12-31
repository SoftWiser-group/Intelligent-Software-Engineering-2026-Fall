const http = require('http');
const fs = require('fs');
const path = require('path');

const ROOT_DIR = path.resolve(__dirname);

const rawPort = process.env.PORT;
const parsedPort = rawPort !== undefined && rawPort !== '' ? Number(rawPort) : NaN;
const PORT = Number.isInteger(parsedPort) && parsedPort > 0 && parsedPort <= 65535 ? parsedPort : 8088;

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.md': 'text/markdown; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.ico': 'image/x-icon',
};

function sendText(res, statusCode, text) {
  res.writeHead(statusCode, { 'Content-Type': 'text/plain; charset=utf-8' });
  res.end(text);
}

const server = http.createServer((req, res) => {
  const urlWithoutQuery = (req.url || '/').split('?')[0];
  let decoded;
  try {
    decoded = decodeURIComponent(urlWithoutQuery);
  } catch {
    sendText(res, 403, 'Forbidden');
    return;
  }

  const normalized = path.posix.normalize(decoded.split('\\').join('/')).replace(/^(\.\.\/)+/, '');

  let relPath;
  if (normalized === '/' || normalized === '' || normalized === '.') {
    relPath = 'index.html';
  } else {
    relPath = normalized.replace(/^\/+/, '');
  }

  const fullPath = path.resolve(ROOT_DIR, relPath);
  const relativeCheck = path.relative(ROOT_DIR, fullPath);
  if (relativeCheck.startsWith('..') || path.isAbsolute(relativeCheck)) {
    sendText(res, 403, 'Forbidden');
    return;
  }

  fs.stat(fullPath, (statErr, stats) => {
    if (statErr) {
      if (statErr.code === 'ENOENT') {
        sendText(res, 404, 'Not Found');
      } else {
        sendText(res, 500, 'Server Error');
      }
      return;
    }

    if (stats.isDirectory()) {
      sendText(res, 404, 'Not Found');
      return;
    }

    fs.readFile(fullPath, (readErr, data) => {
      if (readErr) {
        if (readErr.code === 'ENOENT') {
          sendText(res, 404, 'Not Found');
        } else {
          sendText(res, 500, 'Server Error');
        }
        return;
      }

      const ext = path.extname(fullPath).toLowerCase();
      const contentType = MIME_TYPES[ext] || 'application/octet-stream';
      res.writeHead(200, {
        'Content-Type': contentType,
        'Cache-Control': 'no-cache',
      });
      res.end(data);
    });
  });
});

server.listen(PORT, '127.0.0.1', () => {
  console.log(`[暮城圣剑录] Server running at http://127.0.0.1:${PORT}/`);
});
