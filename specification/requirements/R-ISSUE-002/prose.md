One file per issue and one per comment makes the thread additive by construction: a new comment is a new
file and can never change an earlier one. Numbers are padded for reading but parsed for ordering, so
comment 100 follows comment 99. The front-matter codec is a deliberately small YAML subset with no
library (ADR-ISSUE-5); keys it cannot parse are kept as their raw lines, so a field written by a newer
client survives an older one.
