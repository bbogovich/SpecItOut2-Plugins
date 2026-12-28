"""Query engine: the façade. Every public function, and every name the vault's importers use (cli, server, curation, enrich, edit,
capture, projects, meta, organize, pgstore, tests, eval scripts), stays importable from here.

The code lives in four modules over a leaf (A-VAULT-3), imported one way only:

    query_util     leaf: database opening, option access, coercions, keyword lists
    query_search   scope, full-text passes, recency and coverage, vector candidates   (util)
    query_read     inventories, note reads, stats, doctor, path resolution            (util)
    query_context  node detail, neighborhood, hybrid seeds and search, rerank, `context` (util, search, read)
    query_graph    shortest path and typed-relation routes                             (util, search, read)

Every function returns a plain dict destined for JSON. Ordering, rounding and the tie-break collation are fixed
(see jscompat). The hybrid label is built in query_search, where the seeds are chosen.
"""

from __future__ import annotations

# Every public function stays importable from here, with the constants and the few private names that
# callers reach through this module (a test or an eval script); the helpers the query_* modules share
# are imported from their own modules.
from .query_util import (  # noqa: F401
    with_db,
    js_slice_end,
    sql_int,
    safe_json,
    normalise_keywords,
)
from .query_search import (  # noqa: F401
    search,
    search_signal,
    recency_question,
    recency_search,
    phrase_first,
    fts_ranking,
    LOG_ONLY,
    STOPWORDS,
    query_terms,
    coverage,
    unknown_keyword_error,
    nearest_keywords,
)
from .query_read import (  # noqa: F401
    list_tags,
    list_keywords,
    list_area,
    list_recent,
    read_note,
    node_error_message,
    stats,
    session_check,
    doctor,
    resolve_path,
)
from .query_context import (  # noqa: F401
    CONTEXT_DEPTH,
    CONTEXT_LIMIT,
    node_detail,
    neighborhood,
    hybrid_search,
    entity_mode,
    _entity_list,
    _hybrid_seeds,
    _passage,
    question_like,
    context_seeds,
    fusion_mode,
    context,
)
from .query_graph import (  # noqa: F401
    find_path,
    ROUTE_MAX_HOPS,
    ROUTE_MIN_STRENGTH,
    ROUTE_MIN_LINK,
    route,
)
