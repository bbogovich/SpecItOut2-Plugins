# Dependencies and languages

Third-party dependencies outside the platform's own frameworks are **avoided by default**. Add one
only when it solves a problem that would be prohibitively expensive to build — never for something the
codebase can easily do. Every dependency is carried forever: it changes without requirements, gets
abandoned, and follows its maintainers' priorities.

Before adding one, state in the issue: how hard the feature really is (genuinely hard, or only
unfamiliar); stability (release history, maintenance, bus factor); its own dependency tree; how much
of it would be used; and its licence. Approved dependencies are pinned to the evaluated version
through a committed lockfile or a vendored copy.

**Licences**: never GPL unless the project is itself GPL; treat LGPL with care, since a later version
can move to GPL.

**Languages**: Python for utilities and scripts, native code for applications; Node.js/TypeScript only
where the platform demands it. **Web UI**: web components and CSS by default. React or Angular only when a client or an existing
codebase requires it, as a recorded decision (`impl-web`).
