# Architecture

One page per area: its modules and their responsibilities, key functions, data flow, configuration,
files written, tests and known debt.

```mermaid
flowchart LR
  subgraph plugins[Plugins]
    SIO[SpecItOut: sio, sio-docs]
    VIO[VibeItOut: vio, vio-docs]
    SV[SIO-Vault: sio-vault, sio-ref]
  end
  SH[shared/: sio_docs.py and sio_*.py, lifecycle.py and lifecycle_*.py, policies, templates]
  RT[runtime/specitout: vault, ref, issues, hosts]
  SIO --> SH
  VIO --> SH
  SIO --> RT
  VIO --> RT
  SV --> RT
```

- [SIO-Vault knowledge vault](vault.md): the vault index, retrieval, capture, feedback and curation, and the `sio-vault` client
- [Book references (sio-ref)](references.md): search over a local book library's tables of contents
- [Issue client](issues.md): issues on the `issues` branch, lifecycle labels, the work queue and forge sync
- [Documents tool (sio-docs)](documents.md): Tier A items, change records, releases, checks and the compiled site
- [SpecItOut lifecycle and workflows](lifecycle.md): project initialization, change control, sources, templates and the SpecItOut skills and agents
- [VibeItOut prototyping](vibe.md): the prototype repository, run control, linked commits, health and graduation
- [Plugin packaging and shared infrastructure](packaging.md): the build, the marketplace, launchers, policies, delegation and cost logging
