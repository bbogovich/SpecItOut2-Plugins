# Cross-platform desktop: Positron (.NET host with a web UI)

Positron is the .NET counterpart of Electron (MIT; first release imminent at the time of writing). This
policy is **provisional** until Positron's documentation settles its project template and host API;
until then the bootstrap provides the core, its tests and the web UI folder, and the host project is
created with Positron's own template.

**Layers.** The .NET host owns windows, the file system, native integration and all privileged work; the
web UI renders with web components and CSS — no React or other component framework; the boundary is an
explicit, typed message API validated on the host side. Core logic is a .NET class library with no host
or UI references, tested with xUnit.

**Build** as `impl-windows`: nullable enabled, warnings as errors, latest analyzers. The same security
stance as `impl-electron`: no privileged API reachable from page script except through the declared
messages; a Content-Security-Policy on every page.
