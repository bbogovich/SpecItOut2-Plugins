---
id: F-VIBE-3
title: Turn prompts and documents into queued issues
status: active
version: 0.2.0
rev: 0
page: FEAT.VIBE
slot: features
order: 3
source: [SRC-14, SRC-11, SRC-15, SRC-18]
reverse_engineered: true
hash: 79ddced43e31
---

G1: The developer prompts in plain language; each prompt should become documented, ordered work for the queue instead of code written in the chat.
C1: The vibe-change skill classifies a prompt as a new feature, a change, a bug, a refactor or a question, answers a question in conversation and asks about an ambiguous intent at once.
C2: For a change it defines, designs (when the prototype has a design tier) and specifies first, releasing a minor version of each tier it changed.
C3: It files one issue per buildable step in prerequisite order, each quoting the prompt verbatim, citing its spec refs and dependencies, and labelled `ready` with no approval step.
C4: Issues are queued as planned entries, so filing work never starts it.
C5: The chat session never writes code; every code change is a queued issue.
C6: The vibe-plan skill turns ingested documents (an `ING-n` batch) into a staged plan written by the prototype-planner agent; once the developer confirms it, its stages become milestones of issues, and open issues are amended rather than rewritten.
AC1: After vibe-change on a buildable prompt, its issues appear as planned queue entries and one documents-only commit cites the first of them.
AC2: Every issue vibe-change files has the prompt in its body, at least one spec ref and the label `ready`.
AC3: The prototype-planner writes only `definition/sources/ING-n.plan.md` and creates or edits no issue and no item.
