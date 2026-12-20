**Problem.** Issues were queued and built from screens that had never been drawn (SRC-24); the as-built
screenshot then became the first picture of the screen, after the fact.

**Change.** The developer decided that such issues are refused at `ready` and at the queue, naming the
screens. An exemption with its reason is the only way past, so every exception is written down in the
design tier. A design tier that has not yet named its pack is not gated, which lets existing projects keep
building until they migrate (F-DOCS-12).
