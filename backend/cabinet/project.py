from datetime import datetime, timezone
from fastapi import Depends
from .auth import router, access, db, identity, fail
from .db import today, rows, one, put, change


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def notify(c, pid, actor, body, target, kind="update"):
    eid = put(
        c,
        "events",
        project=pid,
        actor=actor,
        kind=kind,
        body=body,
        target=target,
        stamp=stamp(),
    )
    change(
        c,
        """INSERT INTO notices(event,user) SELECT :e,user FROM members
                  WHERE project=:p AND user!=:u""",
        e=eid,
        p=pid,
        u=actor,
    )


def progress(tasks):
    scope = [t for t in tasks if t["status"] != "cancelled"]
    done = sum(t["status"] == "done" for t in scope)
    total = len(scope)
    return dict(
        done=done,
        total=total,
        percent=(200 * done + total) // (2 * total) if total else None,
    )


def conversation_customer(c, project, uid, customer):
    if project["role"] == "client" and customer in (None, uid):
        return uid
    if (
        project["role"] in ("manager", "admin")
        and customer is not None
        and customer != uid
    ):
        if one(
            c,
            "SELECT 1 FROM members WHERE project=:p AND user=:u AND role='client'",
            p=project["id"],
            u=customer,
        ):
            return customer
    fail(403, "Выберите доступный диалог с заказчиком")


def project_messages(c, pid, customer, after=0):
    return rows(
        c,
        """SELECT m.id,m.user AS sender_id,m.task,m.body,m.stamp,u.name
           FROM messages m JOIN users u ON u.id=m.user
           WHERE m.project=:p AND m.customer=:customer AND m.id>:after ORDER BY m.id""",
        p=pid,
        customer=customer,
        after=after,
    )


@router.get("/projects/{pid}/messages")
def conversation(
    after: int = 0,
    customer: int | None = None,
    project=Depends(access),
    user=Depends(identity),
    c=Depends(db),
):
    owner = conversation_customer(c, project, user["id"], customer)
    return project_messages(c, project["id"], owner, after)


@router.get("/inbox")
def inbox(user=Depends(identity), c=Depends(db)):
    return rows(
        c,
        """SELECT p.id AS project_id,p.name AS project,u.id AS customer,u.name,
             m.body AS preview,m.stamp
        FROM members client JOIN projects p ON p.id=client.project
        JOIN users u ON u.id=client.user
        LEFT JOIN messages m ON m.id=(SELECT max(id) FROM messages
                                      WHERE project=p.id AND customer=u.id)
        WHERE client.role='client' AND u.id!=:uid AND (:admin OR EXISTS (
            SELECT 1 FROM members staff WHERE staff.project=p.id AND staff.user=:uid AND staff.role='manager'
        ))
        ORDER BY m.id DESC,p.name,u.name,u.id""",
        uid=user["id"],
        admin=user["admin"],
    )


def snapshot(c, project, uid):
    p = project["id"]
    day = today(project["timezone"]).isoformat()
    tasks = rows(
        c,
        "SELECT * FROM tasks WHERE project=:p AND status!='cancelled' AND tracker_missing=0 ORDER BY id",
        p=p,
    )
    for t in tasks:
        t.pop("tracker_id", None)
        t.pop("tracker_missing", None)
        t["late"] = t["status"] != "done" and bool(t["due"]) and t["due"] < day
    stages = rows(c, "SELECT * FROM stages WHERE project=:p ORDER BY start,id", p=p)
    for stage in stages:
        stage.update(progress(t for t in tasks if t["stage"] == stage["id"]))
    versions = rows(
        c,
        """SELECT f.id file,f.name,f.category,f.task,v.id,v.label,v.author,v.updated,
        v.description,v.mime,coalesce(r.status,'ready') status,r.assignee,r.due,r.comment,r.decided,u.name actor
        FROM files f JOIN versions v ON v.file=f.id LEFT JOIN requests r ON r.version=v.id
        LEFT JOIN users u ON u.id=r.actor WHERE f.project=:p ORDER BY f.id,v.id DESC""",
        p=p,
    )
    managers = rows(
        c,
        """SELECT u.name FROM members m JOIN users u ON u.id=m.user
                            WHERE m.project=:p AND m.role='manager' ORDER BY u.id""",
        p=p,
    )
    risk = next((t["title"] for t in tasks if t["late"] and t["critical"]), "")
    if project["forecast"] and project["forecast"] > project["release"]:
        risk = "Прогноз позже согласованного релиза"
    return dict(
        project=project,
        today=day,
        risk=risk,
        progress=progress(tasks),
        tasks=tasks,
        stages=stages,
        versions=versions,
        team=rows(c, "SELECT * FROM people WHERE project=:p ORDER BY id", p=p),
        managers=managers,
        notices=rows(
            c,
            """SELECT n.id,n.seen,e.body,e.target,e.stamp FROM notices n
                JOIN events e ON e.id=n.event WHERE n.user=:u AND e.project=:p ORDER BY n.id DESC LIMIT 100""",
            u=uid,
            p=p,
        ),
        messages=project_messages(c, p, uid) if project["role"] == "client" else [],
    )


@router.get("/projects/{pid}")
def project_view(project=Depends(access), user=Depends(identity), c=Depends(db)):
    return snapshot(c, project, user["id"])


@router.post("/projects/{pid}/notices/{nid}")
def read_notice(
    nid: int, project=Depends(access), user=Depends(identity), c=Depends(db)
):
    if not change(
        c,
        """UPDATE notices SET seen=1 WHERE id=:n AND user=:u AND event IN
        (SELECT id FROM events WHERE project=:p)""",
        n=nid,
        u=user["id"],
        p=project["id"],
    ):
        fail(404, "Уведомление недоступно")
    return {"ok": True}
