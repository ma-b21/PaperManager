from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Sequence, Tuple

from sqlalchemy import case, func, literal_column, or_, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from core.models import Paper

_CREATE_FTS_SQL = (
    "CREATE VIRTUAL TABLE IF NOT EXISTS paper_fts "
    "USING fts5(hash UNINDEXED, title, authors, abstract)"
)


def _is_sqlite(engine: Engine) -> bool:
    return engine.dialect.name == "sqlite"


def _is_postgres(engine: Engine) -> bool:
    return engine.dialect.name == "postgresql"


def ensure_search_infrastructure(engine: Engine) -> None:
    if _is_sqlite(engine):
        _ensure_sqlite_fts(engine)
    elif _is_postgres(engine):
        _ensure_postgres_trgm(engine)


def populate_search_index(session: Session) -> None:
    engine = session.bind
    if engine is None:
        return
    if _is_sqlite(engine):
        _ensure_sqlite_index(session)


def synchronize_search_entry(session: Session, paper: Paper) -> None:
    engine = session.bind
    if engine is None:
        return
    if _is_sqlite(engine):
        _upsert_paper_fts(session, paper)


def remove_search_entry(session: Session, hash_value: str) -> None:
    engine = session.bind
    if engine is None:
        return
    if _is_sqlite(engine):
        session.execute(
            text("DELETE FROM paper_fts WHERE hash = :hash"),
            {"hash": hash_value},
        )


@dataclass
class SearchApplicationResult:
    query: any
    orderings: Sequence
    empty: bool = False


def apply_search_filter(session: Session, query, search_term: str) -> SearchApplicationResult:
    if not search_term:
        return SearchApplicationResult(query=query, orderings=())

    engine = session.bind
    if engine is None:
        return SearchApplicationResult(query=query, orderings=())

    if _is_sqlite(engine):
        return _apply_sqlite_search(session, query, search_term)
    if _is_postgres(engine):
        return _apply_postgres_search(query, search_term)

    # Fallback to simple case-insensitive LIKE search
    pattern = f"%{search_term.lower()}%"
    like_clause = func.lower(Paper.title).like(pattern) | \
        func.lower(Paper.authors).like(pattern) | \
        func.lower(Paper.abstract).like(pattern)
    return SearchApplicationResult(
        query=query.filter(like_clause),
        orderings=(Paper.year.desc(), Paper.id.desc()),
    )


def _ensure_sqlite_fts(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(text(_CREATE_FTS_SQL))


def _ensure_postgres_trgm(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS pgroonga"))
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm"))
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS unaccent"))
        connection.execute(
            text(
                "CREATE INDEX IF NOT EXISTS idx_papers_pgroonga "
                "ON papers USING pgroonga ((coalesce(title, '') || ' ' || coalesce(authors, '') || ' ' || coalesce(abstract, '')))"
            )
        )
        connection.execute(
            text(
                "CREATE INDEX IF NOT EXISTS idx_papers_title_trgm "
                "ON papers USING gin ((lower(coalesce(title, ''))) gin_trgm_ops)"
            )
        )


def _ensure_sqlite_index(session: Session) -> None:
    count = session.execute(
        text("SELECT COUNT(*) FROM paper_fts")
    ).scalar() or 0
    if count:
        return
    _rebuild_sqlite_index(session)


def _rebuild_sqlite_index(session: Session) -> None:
    session.execute(text("DELETE FROM paper_fts"))
    papers: Iterable[Tuple[str, str, str, str]] = session.query(
        Paper.hash, Paper.title, Paper.authors, Paper.abstract
    ).all()
    for hash_value, title, authors, abstract in papers:
        session.execute(
            text(
                "INSERT INTO paper_fts(hash, title, authors, abstract) "
                "VALUES (:hash, :title, :authors, :abstract)"
            ),
            {
                "hash": hash_value,
                "title": title or "",
                "authors": authors or "",
                "abstract": abstract or "",
            },
        )
    session.commit()


def _upsert_paper_fts(session: Session, paper: Paper) -> None:
    session.execute(
        text("DELETE FROM paper_fts WHERE hash = :hash"),
        {"hash": paper.hash},
    )
    session.execute(
        text(
            "INSERT INTO paper_fts(hash, title, authors, abstract) "
            "VALUES (:hash, :title, :authors, :abstract)"
        ),
        {
            "hash": paper.hash,
            "title": paper.title or "",
            "authors": paper.authors or "",
            "abstract": paper.abstract or "",
        },
    )


def _apply_sqlite_search(session: Session, query, search_term: str) -> SearchApplicationResult:
    stmt = text(
        "SELECT hash FROM paper_fts "
        "WHERE paper_fts MATCH :query ORDER BY rank"
    )
    hashes: List[str] = [row[0]
                         for row in session.execute(stmt, {"query": search_term})]
    if not hashes:
        return SearchApplicationResult(query=query, orderings=(), empty=True)

    ordering_case = case(
        *((Paper.hash == hash_value, index)
          for index, hash_value in enumerate(hashes)),
        else_=len(hashes)
    )
    filtered_query = query.filter(Paper.hash.in_(hashes))
    return SearchApplicationResult(
        query=filtered_query,
        orderings=(ordering_case, Paper.year.desc(), Paper.id.desc()),
    )


def _normalize_term(term: str) -> str:
    return term.strip()


def _apply_postgres_search(query, search_term: str) -> SearchApplicationResult:
    normalized = _normalize_term(search_term)
    if not normalized:
        return SearchApplicationResult(query=query, orderings=())

    if len(normalized) < 2:
        pattern = f"%{normalized.lower()}%"
        like_clause = func.lower(Paper.title).like(pattern) | \
            func.lower(Paper.authors).like(pattern) | \
            func.lower(Paper.abstract).like(pattern)
        return SearchApplicationResult(
            query=query.filter(like_clause),
            orderings=(Paper.year.desc(), Paper.id.desc()),
        )

    combined = func.concat_ws(
        " ",
        func.coalesce(Paper.title, ""),
        func.coalesce(Paper.authors, ""),
        func.coalesce(Paper.abstract, ""),
    )
    unaccented = func.unaccent(combined)

    match_query = _build_pgroonga_query(normalized)
    if not match_query.strip():
        return SearchApplicationResult(
            query=query.filter(func.false()),
            orderings=(),
            empty=True,
        )

    match_condition = unaccented.op('&@~')(match_query)
    contain_condition = unaccented.op('&@')(normalized)
    search_condition = or_(match_condition, contain_condition)

    filtered_query = query.filter(search_condition)
    hit_exists = filtered_query.with_entities(Paper.hash).limit(1).first()
    if hit_exists:
        score_expr = func.pgroonga_score(
            literal_column("'papers'::regclass"),
            literal_column("ctid"),
        )
        return SearchApplicationResult(
            query=filtered_query,
            orderings=(
                score_expr.desc(),
                Paper.year.desc(),
                Paper.id.desc(),
            ),
        )

    lowered_title = func.lower(func.coalesce(Paper.title, ""))
    lowered_term = normalized.lower()
    trigram_similarity = func.similarity(lowered_title, lowered_term)
    trigram_threshold = 0.08 if len(normalized) >= 6 else 0.1
    trigram_query = query.filter(trigram_similarity >= trigram_threshold)
    trigram_hit = trigram_query.with_entities(Paper.hash).limit(1).first()
    if trigram_hit:
        return SearchApplicationResult(
            query=trigram_query,
            orderings=(
                trigram_similarity.desc(),
                Paper.year.desc(),
                Paper.id.desc(),
            ),
        )

    return SearchApplicationResult(
        query=query.filter(func.false()),
        orderings=(),
        empty=True,
    )


def _build_pgroonga_query(term: str) -> str:
    tokens = [_normalize_token(token)
              for token in term.split() if _normalize_token(token)]
    if not tokens:
        return term
    parts = []
    for token in tokens:
        if len(token) >= 2:
            parts.append(token)
            parts.append(f"{token}*")
        else:
            parts.append(token)
    unique_parts = []
    seen = set()
    for part in parts:
        if part not in seen:
            seen.add(part)
            unique_parts.append(part)
    return " OR ".join(unique_parts)


def _normalize_token(token: str) -> str:
    return token.strip()
