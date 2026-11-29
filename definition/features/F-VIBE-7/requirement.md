---
id: F-VIBE-7
title: Status and answers to waiting questions
status: active
version: 0.2.0
rev: 0
page: FEAT.VIBE
slot: features
order: 7
source: [SRC-14, SRC-15]
reverse_engineered: true
hash: 5317192f3a3b
---

G1: The developer drops in and out of the prototype; they need a short picture of where it stands and a way to answer the questions agents left behind.
C1: `vio run status` gives the run state, queue counts by state, open issues by lifecycle label, the number of questions waiting, the tier versions and the issues completed since the last audit.
C2: The vibe-status skill reports state, queue, questions, health and what changed since the developer last looked, in five lines or fewer.
C3: An agent that cannot settle a decision from the documents or the vault comments the question with options, labels the issue `needs-clarification` and moves on.
C4: The vibe-answer skill shows the waiting questions, records the developer's answer as a comment, labels the issue `feedback-provided` and then `ready`, and queues it again; an answer that changes a feature goes through vibe-change instead.
AC1: `vio run status` on a new prototype reports `state: "stopped"`; with one issue started it reports `queue["in-progress"]: 1`.
AC2: `questions` equals the number of open issues labelled `needs-clarification`.
