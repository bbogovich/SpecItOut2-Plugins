// Pure logic: no Angular import, so it is tested without TestBed (policy impl-web).

/** The greeting text for a name; blank names get a neutral greeting. */
export function greetingFor(name: string | null | undefined): string {
  const clean = (name ?? '').trim();
  return clean ? `Hello, ${clean}` : 'Hello';
}
