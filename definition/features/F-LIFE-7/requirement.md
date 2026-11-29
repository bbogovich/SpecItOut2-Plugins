---
id: F-LIFE-7
title: Verify, correct and deliver
status: active
version: 0.2.0
rev: 0
page: FEAT.LIFE
slot: features
order: 999
source: [SRC-6, SRC-15, SRC-18]
reverse_engineered: true
hash: 2989a3e31937
---

G1: After implementation, verification and acceptance, corrections above the code and the release go/no-go must be recorded, with the decisions left to people.
C1: QA and the PO record verification and acceptance items per work item, with steps and expected results; an agent's result is an observation, a person's is the decision (`sio items`).
C2: A failed item can file a bug and is replaced by a regression item.
C3: The PO accepts a work item once every acceptance item passed and every verification item passed or was skipped.
C4: A bug whose cause lies above the code files a correction in the layer at fault and waits at `spec-gap`; it returns to `diagnosed` once that correction is approved (`sio correct`).
C5: A readiness report lists the release candidate and its checks; the PO's go writes a permanent release record on the implementation site (`sio release`).
AC1: `sio items accept` run by an `agent:` actor is refused.
AC2: `sio release record` without `--go-by human:<alias>` is refused under the default review settings.
AC3: Writing a release record for a version that already has one is refused.
