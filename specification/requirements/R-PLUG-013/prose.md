What a plugin cannot carry (PATH entries for hosts that do not add `bin/`, the global context block, a
project's enablement) is checked by one script, which repairs only when asked.

Migrated from R-INST-001, R-INST-006 and R-INST-007 of the earlier specification (SRC-17). Kept: one check
that names each fix and exits non-zero (R-INST-001.C2), report by default and repair only when asked, without
a model session (R-INST-006.C3–C6), one managed block between markers that is never rewritten when it differs
(R-INST-007.C1, C3, C4). Corrected: the check does not replace an outdated but unedited block (R-INST-007.C2);
it reports every differing block alike. Dropped: the build-age and leftover-installation checks
(R-INST-001.C5, C8), which the script does not make.
