---
id: SRC-20
title: "Report from the mockitdown session: vio commit --docs also commits code"
recorded: 2026-12-14
---

> Reported by the mockitdown session on 2026-12-14, which says the developer asked it to: "vio commit <n> --docs … without --code also commits every changed code file on main." Suggested fix: "If either --code or --docs is given, the side not named commits nothing; its changes appear in left_uncommitted. With neither, keep today's behaviour."
