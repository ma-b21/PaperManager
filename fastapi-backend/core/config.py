from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List

import yaml

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "venues.yml"


@lru_cache()
def load_fetch_tasks() -> List[Dict[str, Any]]:
    """Load fetch task definitions from configuration."""
    if not CONFIG_PATH.exists():
        return []
    with CONFIG_PATH.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    tasks = data.get("tasks", [])
    normalized: List[Dict[str, Any]] = []
    for task in tasks:
        if not isinstance(task, dict):
            continue
        if "key" not in task or "class" not in task:
            continue
        normalized.append(task)
    return normalized


def get_task_config(task_key: str) -> Dict[str, Any]:
    """Retrieve a single task configuration by key."""
    for task in load_fetch_tasks():
        if task.get("key") == task_key:
            return task
    raise KeyError(f"Fetch task '{task_key}' not found")


def refresh_fetch_tasks_cache() -> None:
    """Clear cached configuration so next access reloads from disk."""
    load_fetch_tasks.cache_clear()
