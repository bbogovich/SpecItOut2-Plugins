# Cross-platform desktop: Electron

Electron is the one place this process accepts Node.js and npm (`dependencies`), so keep it lean.

**Security, never relaxed:** `contextIsolation: true`, `sandbox: true`, `nodeIntegration: false`; a
preload exposes a minimal, explicit API through `contextBridge`; IPC channels are an allowlist and every
message is validated in the main process; a Content-Security-Policy on every page; no remote content in
privileged windows.

**UI**: web components and CSS — no React or other component framework; ES modules, no bundler until a
measured need. **Core** logic lives in plain modules with no DOM or Electron imports, tested with
`node --test`.

**Dependencies**: Electron itself and, if needed, a packager; every other npm package needs the
`dependencies` evaluation, a lockfile, and an audit at each release. Update Electron within one major
release of current.
