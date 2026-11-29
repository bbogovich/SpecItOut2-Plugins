---
id: A-REF-1
title: sio-ref library client
status: active
version: 0.2.0
rev: 0
page: ARCH.REF
slot: elements
order: 9
level: module
realizes: [F-REF-1, F-REF-2]
decisions: [ADR-REF-1]
reverse_engineered: true
hash: de97b2871a9b
---

P1: provides: `sio-ref <command>` (`python3 -m specitout.ref`) — `runtime/specitout/ref/cli.py` `main`
P2: provides: `build`, `discover`, `search`, `catalog`, `toc`, `read`, `stats`, `export_work`, `import_summaries` (`library.py`)
P3: provides: `read_epub` (`epub.py`) and `read_pdf`, `entries_from` (`pdf.py`)
P4: provides: the PDF helper `SIO-Vault/native/ref-pdf/main.swift` (PDFKit), built by `SIO-Vault/scripts/setup_ref.sh`
D1: owns: M-REF-1 (`~/.specitout/ref.sqlite`)
K1: `sio-ref` MUST use only the Python standard library; PDFs are read through the helper process.
K2: No model MUST run while the library is indexed.
