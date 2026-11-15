// Run by `npm test` (node --test). Node strips TypeScript types itself, so the .ts module is imported
// directly and no test framework is needed. (.mjs keeps this file out of Next's type check.)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { greetingFor } from '../src/lib/greeting.ts';

test('greets by name', () => {
  assert.equal(greetingFor(' Ada '), 'Hello, Ada');
});

test('blank names get a neutral greeting', () => {
  assert.equal(greetingFor(''), 'Hello');
  assert.equal(greetingFor(undefined), 'Hello');
});
