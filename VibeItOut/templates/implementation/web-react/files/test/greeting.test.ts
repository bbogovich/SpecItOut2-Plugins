// Run by `npm test` (node --test): Node strips the types itself, no test framework needed.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { greetingFor } from '../src/core/greeting.ts';

test('greets by name', () => {
  assert.equal(greetingFor(' Ada '), 'Hello, Ada');
});

test('blank names get a neutral greeting', () => {
  assert.equal(greetingFor(''), 'Hello');
  assert.equal(greetingFor(undefined), 'Hello');
});
