A vector hit below the floor is no evidence: without it every question would seed from the nearest note
however unrelated. Similarities mean different things under different models, so every level is per model
and an index can carry its own calibration (`runtime/eval/calibrate_thresholds.py --write`).

Migrated from R-VAULT-045 of the earlier specification (SRC-17), with F-KNOW-26's calibrated weak-match
signal of the earlier definition (SRC-18).

Rank fusion treats every list's ranks alike, so after a strong full-text match it filled ranks 2–3 with vector neighbours at 0.29–0.35 that nothing supported (VP-8, VP-39: "Psion Series 3a", "QNX Photon", "OS/2 Warp 4"). An all-terms match was never flagged weak, however low its similarity (VP-3). The weak-match level is per model; `sio-vault vectors status` shows the one in effect and where it came from.

Since #35 a vector-only candidate below the weak-match level leaves the fusion when full text found a note
covering every term, and when none did, every candidate at or above the level ranks ahead of the rest, so a
strong match by meaning is not buried under one-word full-text hits. Notes the query names by title (entity
links, opt-in) are not vector-only. Pure vector retrieval (`--retrieval vector`) is unchanged. Replay of the
2026-12-21 baseline set (R-VAULT-030.C9), against the replay before the change: top-1 useful 0.339 → 0.339
(20 of 59), recall@3 0.605 → 0.621; on "Psion Series 3a", "QNX Photon" and "OS/2 Warp 4 Workplace Shell"
ranks 2–3 no longer hold vector-only notes at 0.30–0.35.

Since #38 the best similarity alone decides `weak_match` in hybrid `context`, an all-terms full-text match
included; the earlier rule that an all-terms match was never weak (`VG_WEAK`, `weakMatch: combined`) is gone,
and with it the switch. A full-text answer that covers no more than one term of a several-term query is still
flagged by R-VAULT-007.C9.

Calibration on the 2026-12-21 baseline set (`calibrate_thresholds.py --baseline`, 140 `absent` and 59 `useful`
queries, absent positive, the level with the highest Youden's J): **0.365**, precision 1.000 and recall 0.043
(6 of 140 absent queries flagged, no useful one). At the level in effect, 0.397 with enrichment keys, the same
set gives precision 0.818 and recall 0.064 (9 absent, 2 useful). On this set the best similarity barely
separates the labels (median 0.612 for absent queries, 0.553 for useful ones): no level raises recall without
precision falling below the share of absent queries (0.70). A replay at 0.365 keeps top-1 useful at 0.407 but
lowers recall@3 (0.630 → 0.613) and the replayed weak-flag recall (0.036 → 0.021), so the default was not
changed. The developer decided on #38 (2026-12-28) to keep 0.397: best similarity is not a usable absence
signal on this set, and another signal is a separate issue.
