Doc2query keys give a note the words its future questions will use. They live in the index's key file, never
in the notes, and are written by a local model so note text stays private. Measured with the arctic model,
the answer appeared in the top three for 77.7 % of 233 real queries, against 72.5 % without keys.

New in this specification: the earlier one had no enrichment. F-KNOW-15 of the earlier definition (SRC-18)
asked for the capturing agent to write such questions; as built, a local model writes them.
