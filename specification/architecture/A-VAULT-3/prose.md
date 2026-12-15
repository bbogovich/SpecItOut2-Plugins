Search, expansion, paths and routes, reading and the health reports. Every constant here (hop decay, context
defaults, windows, boosts) records the measurement that set it in a code comment.

The code is `query.py`, a façade that re-exports every name its importers use, over four modules (search, context, graph, read) and a leaf of shared helpers. Imports run one way: the leaf first, then search and read, then context and graph.
