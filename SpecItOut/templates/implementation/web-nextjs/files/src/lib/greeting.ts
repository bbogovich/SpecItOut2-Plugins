// Pure logic: no React or Next.js import, so it is unit-tested with `node --test` (policy impl-web).

/** The greeting text for a name; blank names get a neutral greeting. */
export function greetingFor(name: string | null | undefined): string {
  const clean = (name ?? '').trim();
  return clean ? `Hello, ${clean}` : 'Hello';
}
