import asyncio
import logging
import math
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, Dict, Iterable, List, Optional

from fastapi import FastAPI, HTTPException, Query

from pydantic import BaseModel

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from core.database import Base, engine, SessionLocal
from core.models import Paper
from core.config import load_fetch_tasks
from core.services import run_fetch_task
from core.search import (
    apply_search_filter,
    ensure_search_infrastructure,
    populate_search_index,
)


logger = logging.getLogger("fetch_scheduler")
logging.basicConfig(level=logging.INFO)


class FetchRunRequest(BaseModel):
    key: str
    year: Optional[int] = None


REGISTERED_TASKS: Dict[str, Dict[str, Any]] = {}


def execute_fetch_job(class_path: str, key: str, year: int) -> None:
    """Run a fetch task and log the outcome."""
    try:
        inserted, skipped = run_fetch_task(class_path, year=year)
        logger.info(
            "Fetch job %s (%s) completed: inserted=%s skipped=%s",
            key,
            year,
            inserted,
            skipped,
        )
    except Exception:  # pragma: no cover
        logger.exception("Fetch job %s (%s) failed", key, year)


async def bootstrap_tasks(
    scheduler: AsyncIOScheduler, tasks: Iterable[Dict[str, Any]]
) -> None:
    """Register scheduled jobs and run each task once at startup."""
    REGISTERED_TASKS.clear()
    for task in tasks:
        logger.info("Registering task '%s'", task.get("key"))
        key = task.get("key")
        if not key:
            logger.warning(
                "Encountered task without key, skipping registration")
            continue
        schedule = task.get("schedule", {})
        trigger = schedule.get("trigger", "cron")
        trigger_kwargs = {k: v for k, v in schedule.items() if k != "trigger"}

        years = list(resolve_years(task))
        if not years:
            logger.warning(
                "Task '%s' has no years resolved, skipping", task.get("key"))
            continue

        REGISTERED_TASKS[key] = task

        for year in years:
            logger.info(
                "Scheduling job %s for year %s with trigger %s and kwargs %s",
                task.get("key"),
                year,
                trigger,
                trigger_kwargs,
            )
            scheduler.add_job(
                execute_fetch_job,
                trigger,
                id=f"{task['key']}-{year}",
                replace_existing=True,
                kwargs={
                    "class_path": task["class"],
                    "key": task["key"],
                    "year": year,
                },
                **trigger_kwargs,
            )


def resolve_years(task: Dict[str, Any]) -> Iterable[int]:
    years = task.get("years")
    if years:
        if isinstance(years, (list, tuple)):
            return years
        return [years]

    start_year = task.get("start_year")
    end_year = task.get("end_year")
    if start_year is None:
        logger.warning(
            "Task '%s' missing 'start_year' or 'years'", task.get("key"))
        return []

    current_year = datetime.utcnow().year
    resolved_end = end_year if end_year is not None else current_year + 1
    logger.info(
        "Resolved years for task %s: %s-%s",
        task.get("key"),
        start_year,
        resolved_end,
    )
    return range(int(start_year), int(resolved_end) + 1)


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler: Optional[AsyncIOScheduler] = AsyncIOScheduler()
    scheduler.start()
    try:
        tasks = load_fetch_tasks()
        await bootstrap_tasks(scheduler, tasks)
        yield
    finally:
        scheduler.shutdown(wait=False)


app = FastAPI(title="Literature Manager", lifespan=lifespan)

Base.metadata.create_all(bind=engine)
ensure_search_infrastructure(engine)
with SessionLocal() as session:
    populate_search_index(session)


@app.get("/api/papers")
def list_papers(
    q: Optional[str] = Query(None),
    venue: Optional[str] = Query(None),
    year: Optional[int] = Query(None, ge=0),
    venues: Optional[List[str]] = Query(None),
    years: Optional[List[int]] = Query(None),
    page: int = Query(1, ge=1),
    pageSize: int = Query(10, ge=1, le=100),
):
    db = SessionLocal()
    try:
        query = db.query(Paper)
        page_size = pageSize

        search_applied = apply_search_filter(db, query, q)
        if search_applied.empty:
            return {
                "items": [],
                "total": 0,
                "page": 1,
                "pageSize": page_size,
                "totalPages": 0,
                "venues": [],
                "years": [],
            }
        query = search_applied.query

        if venue:
            query = query.filter(Paper.venue == venue)

        if venues:
            query = query.filter(Paper.venue.in_(venues))

        if year is not None:
            query = query.filter(Paper.year == year)

        if years:
            query = query.filter(Paper.year.in_(years))

        total = query.count()
        page_size = pageSize
        total_pages = math.ceil(total / page_size) if total else 0

        effective_page = page
        if total_pages and effective_page > total_pages:
            effective_page = total_pages

        offset = (effective_page - 1) * page_size if total else 0
        if search_applied.orderings:
            items_query = query.order_by(*search_applied.orderings)
        else:
            items_query = query.order_by(Paper.year.desc(), Paper.id.desc())
        items = items_query.offset(offset).limit(
            page_size).all() if total else []

        result_items = [
            {
                "title": item.title,
                "authors": item.authors,
                "abstract": item.abstract,
                "url": item.url,
                "pdf": item.pdf,
                "year": item.year,
                "venue": item.venue,
                "hash": item.hash,
            }
            for item in items
        ]

        venues_facet = [
            row[0]
            for row in query.with_entities(Paper.venue)
            .distinct()
            .order_by(Paper.venue.asc())
        ]
        years_facet = [
            row[0]
            for row in query.with_entities(Paper.year)
            .distinct()
            .order_by(Paper.year.desc())
        ]

        return {
            "items": result_items,
            "total": total,
            "page": effective_page if total else 1,
            "pageSize": page_size,
            "totalPages": total_pages,
            "venues": venues_facet,
            "years": years_facet,
        }
    finally:
        db.close()


@app.post("/api/fetch/run")
async def trigger_fetch(request: FetchRunRequest):
    task = REGISTERED_TASKS.get(request.key)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    available_years = list(resolve_years(task))
    if not available_years:
        raise HTTPException(
            status_code=400, detail="Task has no configured years")

    if request.year is not None:
        if request.year not in available_years:
            raise HTTPException(
                status_code=400,
                detail="Specified year is not configured for this task",
            )
        years_to_run = [request.year]
    else:
        years_to_run = available_years

    results = []
    for year in years_to_run:
        logger.info("Manually triggering fetch for task %s (%s)",
                    request.key, year)
        inserted, skipped = await asyncio.to_thread(
            run_fetch_task,
            task["class"],
            year=year,
        )
        results.append(
            {"year": year, "inserted": inserted, "skipped": skipped})

    return {"task": request.key, "results": results}
