"""Query engine: the façade. Every name the vault's importers use (cli, server, curation, enrich, edit, capture,
projects, meta, organize, pgstore, tests, eval scripts) stays importable from here.

The code lives in four modules over a leaf (A-VAULT-3), imported one way only:

    query_util     leaf: database opening, option access, coercions, keyword lists
    query_search   scope, full-text passes, recency and coverage, vector candidates   (util)
    query_read     inventories, note reads, stats, doctor, path resolution            (util)
    query_context  node detail, neighborhood, hybrid seeds, rerank, `context`          (util, search, read)
    query_graph    shortest path and typed-relation routes                             (util, search, read)

Every function returns a plain dict destined for JSON. Ordering, rounding and the tie-break collation are fixed
(see jscompat). The hybrid label is built where the seeds are chosen: f"hybrid: full-text {fts_ranking(opts)} + chunk vectors".
"""

from __future__ import annotations

from .query_util import (  # noqa: F401
    HOP_DECAY,
    with_db,
    _cfg_of,
    _opt,
    js_slice_end,
    sql_int,
    safe_json,
    _split_paths,
    normalise_keywords,
)
from .query_search import (  # noqa: F401
    TYPE_BOOST,
    HUB_HINT,
    _Scope,
    search,
    search_signal,
    _HANDOFF,
    _HANDOFF_WORDS,
    RECENCY_DAYS,
    recency_question,
    recency_search,
    _NAME,
    phrase_first,
    fts_ranking,
    LOG_ONLY,
    _search_pass,
    COVERAGE_WINDOW,
    STOPWORDS,
    _WORD,
    query_terms,
    _found_in,
    coverage,
    _terms_per_path,
    _no_match_hint,
    unknown_keyword_error,
    nearest_keywords,
    _exact_name_rows,
    _FTS_SQL,
    _scoped_fts,
    _fts_query,
    _db_file,
    _eligible_paths,
    _vector_list,
    _rows_by_path,
    _recency_boost,
)
from .query_read import (  # noqa: F401
    list_tags,
    list_keywords,
    list_area,
    list_recent,
    read_note,
    node_error_message,
    _FM_STRIP,
    _strip_frontmatter,
    _extract_section,
    stats,
    session_check,
    _inbox,
    doctor,
    resolve_path,
    _title_of,
)
from .query_context import (  # noqa: F401
    CONTEXT_DEPTH,
    CONTEXT_LIMIT,
    node_detail,
    _fmt_edge,
    neighborhood,
    FUSE_DEPTH,
    _ENTITY_STOP,
    ENTITY_MAX_TOKENS,
    _tokens,
    entity_mode,
    _entity_list,
    _hybrid_seeds,
    _hybrid_seeds_one,
    RERANK_DEPTH,
    _passage,
    _QUESTION,
    question_like,
    _rerank,
    context_seeds,
    fusion_mode,
    weak_mode,
    context,
    _round_two_command,
)
from .query_graph import (  # noqa: F401
    find_path,
    _lt,
    _build_path,
    ROUTE_MAX_HOPS,
    ROUTE_MIN_STRENGTH,
    ROUTE_MIN_LINK,
    route,
)
