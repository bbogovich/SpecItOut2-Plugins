---
id: TC-2
title: Governed commands without their policy
verifies: [C8]
---

A staged agent whose body says to run `sio-cost mark` and requests no topic governing it is reported; after adding the topic the audit prints OK. Both released plugins audit OK.
