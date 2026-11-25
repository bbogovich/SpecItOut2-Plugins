// Domain logic: no DOM, no Electron, so it runs under node --test.
export function title(name) {
  return name || "{{name}}";
}
