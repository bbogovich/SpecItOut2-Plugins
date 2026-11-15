// Domain logic: no node:http import, so it is tested directly and ports to the production server.

/** Whether the service's dependencies are usable. */
export function ready() {
  return true;
}

/** Validate and normalise a greeting request; throws a typed error for bad input. */
export function greet(input) {
  const name = typeof input?.name === 'string' ? input.name.trim() : '';
  if (!name) throw Object.assign(new Error('name is required'), { status: 400 });
  return { greeting: `Hello, ${name}` };
}
