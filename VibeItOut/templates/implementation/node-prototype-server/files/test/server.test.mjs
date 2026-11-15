import { test } from 'node:test';
import assert from 'node:assert/strict';
import { makeServer } from '../src/server.mjs';
import { greet } from '../src/core.mjs';

async function withServer(fn) {
  const server = makeServer().listen(0, '127.0.0.1');
  await new Promise((r) => server.once('listening', r));
  try {
    await fn(`http://127.0.0.1:${server.address().port}`);
  } finally {
    server.close();
  }
}

test('core validates input', () => {
  assert.deepEqual(greet({ name: ' Ada ' }), { greeting: 'Hello, Ada' });
  assert.throws(() => greet({}), /name is required/);
});

test('health is ok with security headers', () => withServer(async (base) => {
  const r = await fetch(`${base}/health`);
  assert.equal(r.status, 200);
  assert.equal(r.headers.get('x-content-type-options'), 'nosniff');
  assert.ok(r.headers.get('x-request-id'));
}));

test('bad input is a 400, unknown path a 404', () => withServer(async (base) => {
  assert.equal((await fetch(`${base}/greet`, { method: 'POST', body: '{}' })).status, 400);
  assert.equal((await fetch(`${base}/nope`)).status, 404);
}));
