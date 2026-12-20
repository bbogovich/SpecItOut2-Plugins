A vector hit below the floor is no evidence: without it every question would seed from the nearest note
however unrelated. Similarities mean different things under different models, so every level is per model
and an index can carry its own calibration (`runtime/eval/calibrate_thresholds.py --write`).

Migrated from R-VAULT-045 of the earlier specification (SRC-17), with F-KNOW-26's calibrated weak-match
signal of the earlier definition (SRC-18).

Rank fusion treats every list's ranks alike, so after a strong full-text match it filled ranks 2–3 with vector neighbours at 0.29–0.35 that nothing supported (VP-8, VP-39: "Psion Series 3a", "QNX Photon", "OS/2 Warp 4"). An all-terms match was never flagged weak, however low its similarity (VP-3). The weak-match level is per model: 0.397 for snowflake-arctic-embed-m-v1.5 with enrichment keys, not the 0.7 earlier texts gave, which was bge-small's.
