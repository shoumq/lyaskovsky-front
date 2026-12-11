"""One-way synchronization from an explicitly shared Tracker queue."""

import asyncio
import logging
import os
import time
from datetime import date
from urllib.parse import parse_qs, urlsplit

import httpx
from fastapi import Depends
from pydantic import BaseModel, Field

from .auth import access, admin, db, fail, router, staff
from .db import change, one, put, rows, transaction

SEARCH_URL = "https://api.tracker.yandex.net/v3/issues/_search"
SYNC_INTERVAL = 300
LOG = logging.getLogger(__name__)
STATUS = {
    "new": "plan",
    "open": "plan",
    "inProgress": "work",
    "paused": "work",
    "done": "done",
    "resolved": "done",
    "closed": "done",
    "cancelled": "cancelled",
}


class TrackerError(Exception):
    pass


def tracker_headers():
    token = os.getenv("TRACKER_OAUTH_TOKEN", "").strip()
    org = os.getenv("TRACKER_ORG_ID", "").strip()
    cloud = os.getenv("TRACKER_CLOUD_ORG_ID", "").strip()
    if not token or bool(org) == bool(cloud):
        return None
    return {
        "Authorization": "OAuth " + token,
        ("X-Cloud-Org-ID" if cloud else "X-Org-ID"): cloud or org,
    }


def parse_issue(issue, queue):
    if issue["queue"]["key"] != queue:
        raise TrackerError("Трекер вернул задачу из другой очереди.")
    ident = issue["id"]
    key = issue["key"]
    title = issue["summary"].strip()
    if not isinstance(ident, str) or not 1 <= len(ident) <= 128 or not key or not title:
        raise ValueError("Invalid issue")
    status_type = (issue.get("statusType") or {}).get("key")
    status_key = issue["status"]["key"]
    status = STATUS.get(status_type) or STATUS.get(status_key, "plan")
    deadline = issue.get("deadline")
    return dict(
        tracker_id=ident,
        tracker_key=key[:64],
        title=title[:180],
        status=status,
        due=date.fromisoformat(deadline).isoformat() if deadline else "",
        tracker_assignee=((issue.get("assignee") or {}).get("display") or "")[:180],
    )


def fetch_queue(client, queue):
    page_id = None
    seen_pages = set()
    issues = {}
    try:
        for _ in range(100):
            params = {"perPage": 100}
            if page_id:
                params["id"] = page_id
            response = client.post(SEARCH_URL, params=params, json={"queue": queue})
            if response.status_code in (401, 403, 404):
                raise TrackerError("Проверьте токен и доступ к очереди в Трекере.")
            if response.status_code == 429:
                raise TrackerError(
                    "Достигнут лимит запросов к Трекеру. Повторим позже."
                )
            response.raise_for_status()
            batch = response.json()
            if not isinstance(batch, list):
                raise ValueError("Invalid issue list")
            for item in batch:
                issue = parse_issue(item, queue)
                issues[issue["tracker_id"]] = issue
            link = response.links.get("next")
            if not link:
                return issues
            # Reuse only the cursor. Credentials always go to the fixed API host.
            page_id = parse_qs(urlsplit(link["url"]).query).get("id", [""])[0]
            if not page_id or len(page_id) > 1024 or page_id in seen_pages:
                raise ValueError("Invalid cursor")
            seen_pages.add(page_id)
    except httpx.HTTPError:
        raise TrackerError(
            "Не удалось получить задачи из Трекера. Повторим позже."
        ) from None
    except (ValueError, KeyError, TypeError, AttributeError):
        raise TrackerError("Трекер вернул данные в неожиданном формате.") from None
    raise TrackerError("Очередь слишком большая для синхронизации.")


def apply_issues(c, binding, issues):
    p = binding["project"]
    existing = rows(
        c,
        """SELECT id,tracker_id,tracker_missing FROM tasks
                           WHERE project=:p AND tracker_id IS NOT NULL""",
        p=p,
    )
    local_ids = {row["tracker_id"]: row for row in existing}
    for ident, issue in issues.items():
        local = local_ids.get(ident)
        if local:
            change(
                c,
                """UPDATE tasks SET title=:title,due=:due,status=:status,tracker_key=:tracker_key,
                          tracker_assignee=:tracker_assignee,tracker_missing=0 WHERE id=:id""",
                **issue,
                id=local["id"],
            )
        else:
            put(c, "tasks", project=p, stage=binding["stage"], result="", **issue)
    for row in existing:
        if row["tracker_id"] not in issues and not row["tracker_missing"]:
            change(c, "UPDATE tasks SET tracker_missing=1 WHERE id=:id", id=row["id"])


def sync_once(headers, transport=None):
    now = int(time.time())
    with transaction(True) as c:
        binding = one(
            c,
            """SELECT * FROM tracker_bindings
                            WHERE requested=1 OR coalesce(last_attempt,0)<=:due
                            ORDER BY requested DESC,coalesce(last_attempt,0),project LIMIT 1""",
            due=now - SYNC_INTERVAL,
        )
        if not binding:
            return False
        p = binding["project"]
        change(
            c,
            "UPDATE tracker_bindings SET requested=0,last_attempt=:now WHERE project=:p",
            now=now,
            p=p,
        )
    try:
        with httpx.Client(
            headers=headers, timeout=10, trust_env=False, transport=transport
        ) as client:
            issues = fetch_queue(client, binding["queue"])
    except TrackerError as e:
        with transaction(True) as c:
            change(
                c,
                """UPDATE tracker_bindings SET error=:error
                          WHERE project=:p AND queue=:q AND last_attempt=:now""",
                error=str(e),
                p=p,
                q=binding["queue"],
                now=now,
            )
        return True
    with transaction(True) as c:
        current = one(c, "SELECT * FROM tracker_bindings WHERE project=:p", p=p)
        if (
            current
            and current["queue"] == binding["queue"]
            and current["last_attempt"] == now
        ):
            apply_issues(c, current, issues)
            change(
                c,
                "UPDATE tracker_bindings SET last_success=:now,error=NULL WHERE project=:p",
                now=now,
                p=p,
            )
    return True


async def tracker_loop(headers):
    while True:
        try:
            processed = await asyncio.to_thread(sync_once, headers)
        except Exception:
            LOG.error("Tracker synchronization failed")
            processed = False
        await asyncio.sleep(2 if processed else 15)


class TrackerBinding(BaseModel):
    queue: str = Field(pattern=r"^[A-Z][A-Z0-9_]{0,31}$")
    stage: int


@router.get("/projects/{pid}/tracker")
def tracker_info(project=Depends(staff), c=Depends(db)):
    binding = one(c, "SELECT * FROM tracker_bindings WHERE project=:p", p=project["id"])
    return {"configured": tracker_headers() is not None, "binding": binding}


@router.post("/projects/{pid}/tracker")
def configure_tracker(
    data: TrackerBinding, project=Depends(access), user=Depends(admin), c=Depends(db)
):
    p = project["id"]
    if not one(
        c, "SELECT id FROM stages WHERE id=:id AND project=:p", id=data.stage, p=p
    ):
        fail(422, "Выберите этап этого проекта")
    if one(
        c,
        "SELECT project FROM tracker_bindings WHERE queue=:queue AND project!=:p",
        queue=data.queue,
        p=p,
    ):
        fail(409, "Эта очередь уже используется в другом проекте")
    current = one(c, "SELECT queue FROM tracker_bindings WHERE project=:p", p=p)
    if (
        current
        and current["queue"] != data.queue
        and one(
            c,
            "SELECT id FROM tasks WHERE project=:p AND tracker_id IS NOT NULL LIMIT 1",
            p=p,
        )
    ):
        fail(409, "В проект уже импортированы задачи из другой очереди")
    change(
        c,
        """INSERT INTO tracker_bindings(project,queue,stage) VALUES (:p,:queue,:stage)
                 ON CONFLICT(project) DO UPDATE SET queue=:queue,stage=:stage,requested=1,error=NULL""",
        p=p,
        queue=data.queue,
        stage=data.stage,
    )
    return {"ok": True}


@router.post("/projects/{pid}/tracker/sync")
def request_sync(project=Depends(staff), c=Depends(db)):
    if not tracker_headers():
        fail(503, "Доступ к API Трекера ещё не настроен на сервере")
    if not change(
        c,
        """UPDATE tracker_bindings SET requested=1 WHERE project=:p""",
        p=project["id"],
    ):
        fail(422, "Привяжите очередь Трекера к проекту")
    return {"ok": True}
