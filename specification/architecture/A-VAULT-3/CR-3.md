---
id: A-VAULT-3.CR-3
target: A-VAULT-3
kind: correction
version: 0.7.1
date: 2026-12-16
issue: "#23"
summary: "as audited (#23): names the module that holds each function after the splits (node_detail in query_context.py; dump_fm in sio_items.py; sio_docs.py an entry point over sibling modules)"
from: 700e66f3e596
to: f864cfa6c753
---

## Clauses

@ P1 edit
~ provides: `search`, `search_signal`, `recency_search`, `context`, `neighborhood`, `find_path`, `route` (`query_search.py`: `search`, `search_signal`, `recency_search`; `query_context.py`: `context`, [-`neighborhood`;-]{+`neighborhood`, `node_detail`;+} `query_graph.py`: `find_path`, `route`; all re-exported by the façade `query.py`, which keeps every name its importers use)
@ P2 edit
~ provides: `read_note`,[- `node_detail`,-] `list_tags`, `list_keywords`, `list_area`, `list_recent`, `stats`, `doctor`, `session_check`, `resolve_path` (`query_read.py`, also re-exported by `query.py`; `query_util.py` is the leaf the four share)

## Files

(none)
