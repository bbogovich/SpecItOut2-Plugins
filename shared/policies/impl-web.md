# Web front ends

Applies to browser front ends: `web-generic`, `web-angular`, `web-react`, `web-nextjs`. Electron renderers
follow `impl-electron`.

**Framework choice.** The default is no framework: custom elements with shadow DOM, CSS (custom
properties, grid, container queries) and native ES modules, served as static files with no build step.
Angular, React or Next.js are used only when the client requires one, recorded as a decision in the
project; the choice is not reopened per feature. Next.js is a front end or backend-for-frontend, never
the API: business logic and data access live in a production server template (`impl-server`).

**Structure.** Pure logic (validation, formatting, state transitions) lives in modules with no DOM or
framework import and is unit-tested with Node's built-in runner or the framework's runner. Components
render state and forward events; they hold no business rules. Routes, if any, map to the screens named
in the requirements.

**Security.** A Content-Security-Policy on every page, sent as a header by the server: no
`'unsafe-inline'` or `'unsafe-eval'` for scripts, `object-src 'none'`, `base-uri 'none'`,
`frame-ancestors 'none'`, and `require-trusted-types-for 'script'` where the framework supports it.
Text goes into the DOM through `textContent` or the framework's escaping; `innerHTML`,
`dangerouslySetInnerHTML`, `bypassSecurityTrust*`, `eval` and `document.write` need a recorded reason and
a sanitizer. Tokens are never stored in `localStorage`; the server sets HttpOnly cookies. Any asset from a
CDN has a pinned version and Subresource Integrity — better, it is copied into the repository.

**Dependencies.** npm is tolerated here only as front-end tooling: the scaffolder's packages, then each
addition through the `dependencies` evaluation, with its install scripts and transitive count read
first. `package-lock.json` is committed, CI installs with `npm ci`, `npm audit` runs before each release,
and the framework stays within its supported majors (security patches applied the week they ship —
Next.js and React especially). No state-management, CSS-in-JS or UI-kit library by default.

**Build and output.** Build to static files wherever the requirements allow (`output: 'export'` for
Next.js, the Angular and Vite browser builds); a Node runtime in production is only the Next.js BFF case.
Budgets: the initial JavaScript a page ships is measured at each release and a regression is a defect.

**Quality.** Semantic HTML first, ARIA only to fill gaps; keyboard operable; WCAG 2.2 AA contrast;
responsive from phone to desktop; `prefers-color-scheme` and `prefers-reduced-motion` respected.
