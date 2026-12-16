Search, expansion, paths and routes, reading and the health reports. Every constant here (hop decay, context
defaults, windows, boosts) records the measurement that set it in a code comment.

The code is `query.py`, a façade that re-exports every public function and every name its importers use (the helpers and constants the four modules share are imported from their own modules, #25), over four modules (search, context, graph, read) and a leaf of shared helpers. Imports run one way: the leaf first, then search and read, then context and graph.

The label that names the hybrid ranking (`hybrid: full-text <ranking> + chunk vectors …`) is built in `query_search.py`, where the vector list is made; the façade carries no copy of it, and the test of the label (`runtime/tests/test_vault_assessment_2026_11_18.py`) reads that module.
