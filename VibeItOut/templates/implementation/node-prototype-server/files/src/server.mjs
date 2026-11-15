// PROTOTYPE ONLY — Node.js is not allowed for production servers (policy impl-server).
// Standard library only; the security headers and limits mirror the production templates so the
// prototype's behaviour carries over.
import { createServer } from 'node:http';
import { randomUUID } from 'node:crypto';
import { pathToFileURL } from 'node:url';
import { greet, ready } from './core.mjs';

const MAX_BODY = Number(process.env.{{env}}_MAX_BODY_BYTES ?? 1024 * 1024);

const HEADERS = {
  'content-type': 'application/json',
  'content-security-policy': "default-src 'none'; frame-ancestors 'none'",
  'x-content-type-options': 'nosniff',
  'referrer-policy': 'no-referrer',
  'cache-control': 'no-store',
};

function send(res, status, body, id) {
  res.writeHead(status, { ...HEADERS, 'x-request-id': id });
  res.end(JSON.stringify(body));
}

async function readJson(req) {
  let size = 0;
  const chunks = [];
  for await (const c of req) {
    size += c.length;
    if (size > MAX_BODY) throw Object.assign(new Error('body too large'), { status: 413 });
    chunks.push(c);
  }
  try {
    return JSON.parse(Buffer.concat(chunks).toString('utf8') || '{}');
  } catch {
    throw Object.assign(new Error('invalid JSON'), { status: 400 });
  }
}

export function makeServer() {
  return createServer(async (req, res) => {
    const id = randomUUID();
    const start = Date.now();
    const path = new URL(req.url, 'http://localhost').pathname;
    try {
      if (req.method === 'GET' && path === '/health') send(res, 200, { status: 'ok' }, id);
      else if (req.method === 'GET' && path === '/ready') send(res, ready() ? 200 : 503, { status: ready() ? 'ready' : 'not ready' }, id);
      else if (req.method === 'POST' && path === '/greet') send(res, 200, greet(await readJson(req)), id);
      else send(res, 404, { error: 'not found' }, id);
    } catch (e) {
      send(res, e.status ?? 500, { error: e.status ? e.message : 'internal error', request_id: id }, id);
    }
    // One JSON line per request: never headers, bodies or query strings.
    console.log(JSON.stringify({ request_id: id, method: req.method, path, status: res.statusCode, ms: Date.now() - start }));
  }).setTimeout(10_000);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [host, port] = (process.env.{{env}}_ADDR ?? '127.0.0.1:8080').split(':');
  const server = makeServer().listen(Number(port), host, () => console.log(JSON.stringify({ msg: 'listening', host, port })));
  process.on('SIGTERM', () => server.close(() => process.exit(0)));
}
