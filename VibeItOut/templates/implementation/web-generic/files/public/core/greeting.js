// Pure logic: no DOM access, so it is unit-tested with `node --test` (policy impl-web).

/** The greeting text for a name; blank names get a neutral greeting. */
export function greetingFor(name) {
  const clean = String(name ?? '').trim();
  return clean ? `Hello, ${clean}` : 'Hello';
}
