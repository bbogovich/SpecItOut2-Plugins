import { test } from 'node:test';
import assert from 'node:assert/strict';
import { greetingFor } from '../public/core/greeting.js';

test('greets by name', () => {
  assert.equal(greetingFor(' Ada '), 'Hello, Ada');
});

test('blank names get a neutral greeting', () => {
  assert.equal(greetingFor(''), 'Hello');
  assert.equal(greetingFor(null), 'Hello');
});
