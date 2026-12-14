---
id: TC-2
title: Policies name commands that exist
verifies: [C6, C7, C8]
---

A build test extracts each `sio …`, `sio-docs …`, `sio-cost …`, `sio-delegate …` and `sio-policy …` command (their `vio` forms in VibeItOut) from the staged policies, skills and agents and checks its verb, and the options it names, against that plugin's parsers. Before the fix it fails on `vio config set`, `vio plan`, `vio issues create --milestone` and `sio config --set-token`. `sio-policy show cost` and `show forge` print those rules; the policy audit finds no sentence stated twice.
