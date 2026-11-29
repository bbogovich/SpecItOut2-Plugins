---
id: TC-2
title: No issue
verifies: [C1, C2, C3, C6, C7, C8]
---

`next` on a pausing run returns the C1 reason and the state `stopped`; on a stopped run the C2 reason; with the issue client failing, `dispatch_error`; with every waiting issue's dependency open, `blocked`; with nothing waiting, the C7 reason and `stopped`. No automated test yet.
