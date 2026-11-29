---
id: F-DOCS-6
title: Reading only what a task needs
status: active
version: 0.2.0
rev: 0
page: FEAT.DOCS
slot: features
order: 6
hash: 8434c6034c81
source: [SRC-3, SRC-5, SRC-18]
reverse_engineered: true
---

G1: An agent should load one item, or the changes between two versions, rather than whole pages.
C1: `sio-docs show` prints an item as one header line and its clauses, optionally with its prose, test cases and change history.
C2: `sio-docs lens` prints an item with the items it stands on, the items realizing it, the scoped items it owns and the items requiring it.
C3: `sio-docs changes FROM TO` lists the net clause changes of every item changed between two versions, or every change record with `--each`.
C4: `sio-docs map`, and every build, writes `primer/map.md`, one line per item.
C5: `sio-docs locate` ranks the items a loose description is about, with the clauses that matched.
C6: Items list their prerequisites in `requires`, and `sio-docs order` lists items in prerequisite order.
AC1: `sio-docs changes 0.1.0 0.2.0` lists exactly the items whose content differs between the two versions and ends with `# <n> item(s) changed in (0.1.0, 0.2.0]`.
AC2: `sio-docs order` lists every prerequisite before the items that require it.
AC3: `sio-docs locate "<words>"` returns JSON giving each match's score, tier, ID, title, matched words and matched clauses.
