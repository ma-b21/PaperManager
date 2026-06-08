from __future__ import annotations

from importlib import import_module
from typing import Dict, Tuple, Type

from core.database import SessionLocal
from core.models import Paper
from core.utils import generate_paper_hash
from core.fetcher_base import BaseFetcher
from core.search import synchronize_search_entry

FETCHER_CLASS_CACHE: Dict[str, Type[BaseFetcher]] = {}


def resolve_fetcher(class_path: str) -> Type[BaseFetcher]:
    """Resolve fetcher class from dotted path and cache the lookup."""
    if class_path in FETCHER_CLASS_CACHE:
        return FETCHER_CLASS_CACHE[class_path]
    module_name, _, class_name = class_path.rpartition(".")
    if not module_name:
        raise ImportError(f"Invalid fetcher class path: {class_path}")
    module = import_module(module_name)
    fetcher_cls = getattr(module, class_name, None)
    if fetcher_cls is None:
        raise ImportError(
            f"Fetcher class '{class_name}' not found in '{module_name}'")
    if not issubclass(fetcher_cls, BaseFetcher):
        raise TypeError(f"Fetcher '{class_path}' must inherit BaseFetcher")
    FETCHER_CLASS_CACHE[class_path] = fetcher_cls
    return fetcher_cls


def run_fetch_task(class_path: str, *, year: int) -> Tuple[int, int]:
    """Execute a fetcher task and persist new papers to database."""
    fetcher_cls = resolve_fetcher(class_path)
    fetcher = fetcher_cls()
    papers = fetcher.fetch(year)

    inserted, skipped = 0, 0
    db = SessionLocal()
    try:
        for paper in papers:
            paper = normalize_paper(paper, year)
            exists = db.query(Paper).filter_by(hash=paper["hash"]).first()
            if exists:
                skipped += 1
                continue
            paper_obj = Paper(**paper)
            db.add(paper_obj)
            db.flush()
            synchronize_search_entry(db, paper_obj)
            inserted += 1
        db.commit()
    finally:
        db.close()
    return inserted, skipped


def normalize_paper(paper: Dict, year: int) -> Dict:
    """Ensure paper payload conforms to model expectations."""
    base = dict(paper)
    base.setdefault("year", year)
    if isinstance(base.get("authors"), list):
        base["authors"] = ", ".join(base["authors"])
    if not base.get("hash"):
        base["hash"] = generate_paper_hash(
            base.get("title", ""), base.get("authors", ""))
    return base
