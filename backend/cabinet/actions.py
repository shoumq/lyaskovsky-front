from datetime import date
from typing import Literal
from uuid import UUID
from fastapi import Depends
from pydantic import BaseModel, Field
from .auth import router, identity, db, access, staff, admin, Short, Body, fail
from .db import one, put, change, rows, today
from .project import conversation_customer, notify, stamp
from .materials import validate_file


def scoped(c, table, pid, oid):
    obj = one(c, f"SELECT * FROM {table} WHERE id=:id AND project=:p", id=oid, p=pid)
    if not obj:
        fail(404, "Запись недоступна")
    return obj


class Decision(BaseModel):
    status: Literal["approved", "revision"]
    comment: str = Field(default="", max_length=5000)


@router.post("/projects/{pid}/versions/{vid}/decision")
def decide(
    vid: int,
    data: Decision,
    project=Depends(access),
    user=Depends(identity),
    c=Depends(db),
):
    p = project["id"]
    v = one(
        c,
        """SELECT r.*,f.name,v.label FROM requests r JOIN versions v ON v.id=r.version
        JOIN files f ON f.id=v.file WHERE r.version=:v AND f.project=:p""",
        v=vid,
        p=p,
    )
    if not v:
        fail(404, "Версия недоступна")
    if project["role"] != "client" or v["assignee"] != user["id"]:
        fail(403, "Решение принимает назначенный представитель")
    if v["status"] != "pending":
        fail(409, "Запрос закрыт. Проверьте актуальную версию материала.")
    if data.status == "revision" and len(data.comment.strip()) < 5:
        fail(422, "Опишите необходимые правки")
    change(
        c,
        "UPDATE requests SET status=:s,comment=:b,actor=:u,decided=:t WHERE version=:v AND status='pending'",
        s=data.status,
        b=data.comment.strip(),
        u=user["id"],
        t=stamp(),
        v=vid,
    )
    label = "Согласовано" if data.status == "approved" else "Нужны правки"
    notify(
        c,
        p,
        user["id"],
        f"{label} · {v['name']} {v['label']}",
        f"approvals?version={vid}",
    )
    return {"ok": True}


class Message(BaseModel):
    body: Body
    customer: int | None = None
    task: int | None = None
    nonce: UUID


@router.post("/projects/{pid}/messages")
def message(
    data: Message, project=Depends(access), user=Depends(identity), c=Depends(db)
):
    owner = conversation_customer(c, project, user["id"], data.customer)
    p = project["id"]
    if data.task is not None:
        scoped(c, "tasks", p, data.task)
    if not one(
        c,
        "SELECT id FROM messages WHERE project=:p AND user=:u AND nonce=:n",
        p=p,
        u=user["id"],
        n=str(data.nonce),
    ):
        put(
            c,
            "messages",
            project=p,
            customer=owner,
            user=user["id"],
            task=data.task,
            body=data.body,
            stamp=stamp(),
            nonce=str(data.nonce),
        )
        from_customer = project["role"] == "client"
        target = f"messages?customer={owner}" if from_customer else "overview?chat=1"
        event = put(
            c,
            "events",
            project=p,
            actor=user["id"],
            kind="message",
            body="Сообщение · " + user["name"],
            target=target,
            stamp=stamp(),
        )
        if from_customer:
            change(
                c,
                """INSERT INTO notices(event,user) SELECT :e,user FROM members
                         WHERE project=:p AND role='manager'""",
                e=event,
                p=p,
            )
        else:
            put(c, "notices", event=event, user=owner)
    return {"ok": True}


class Schedule(BaseModel):
    release: date
    forecast: date | None = None


@router.post("/projects/{pid}/schedule")
def schedule(
    data: Schedule, project=Depends(staff), user=Depends(identity), c=Depends(db)
):
    change(
        c,
        "UPDATE projects SET release=:r,forecast=:f WHERE id=:p",
        r=data.release.isoformat(),
        f=data.forecast.isoformat() if data.forecast else None,
        p=project["id"],
    )
    notify(
        c,
        project["id"],
        user["id"],
        f"Релиз {project['release']} → {data.release}. Прогноз {data.forecast or data.release}",
        "overview",
        kind="schedule",
    )
    return {"ok": True}


class Stage(BaseModel):
    id: int | None = None
    name: Short
    start: date
    end: date
    main: bool = False


@router.post("/projects/{pid}/stages")
def stage(data: Stage, project=Depends(staff), user=Depends(identity), c=Depends(db)):
    p = project["id"]
    if data.end < data.start:
        fail(422, "Проверьте даты этапа")
    if data.main:
        change(c, "UPDATE stages SET main=0 WHERE project=:p", p=p)
    fields = data.model_dump(mode="json", exclude={"id"})
    old = None
    if data.id:
        old = scoped(c, "stages", p, data.id)
        change(
            c,
            "UPDATE stages SET name=:name,start=:start,end=:end,main=:main WHERE id=:id",
            **fields,
            id=data.id,
        )
        sid = data.id
    else:
        sid = put(c, "stages", project=p, **fields)
    before = f"{old['start']} — {old['end']} → " if old else ""
    notify(
        c,
        p,
        user["id"],
        f"{data.name} · {before}{data.start} — {data.end}",
        f"overview?stage={sid}",
        kind="schedule",
    )
    return {"id": sid}


class Task(BaseModel):
    id: int | None = None
    title: Short
    result: str = Field(max_length=5000)
    stage: int
    person: int | None = None
    due: date | None
    status: Literal["plan", "work", "done", "cancelled"]
    critical: bool = False


@router.post("/projects/{pid}/tasks")
def task(data: Task, project=Depends(staff), user=Depends(identity), c=Depends(db)):
    p = project["id"]
    scoped(c, "stages", p, data.stage)
    if data.person is not None:
        scoped(c, "people", p, data.person)
    fields = data.model_dump(mode="json", exclude={"id"})
    fields["result"] = data.result.strip()
    if data.id:
        old = scoped(c, "tasks", p, data.id)
        if old["tracker_id"]:
            change(
                c,
                "UPDATE tasks SET stage=:stage,result=:result,critical=:critical WHERE id=:id",
                stage=data.stage,
                result=fields["result"],
                critical=data.critical,
                id=data.id,
            )
            return {"id": data.id}
        if data.due is None or not fields["result"]:
            fail(422, "Укажите срок и ожидаемый результат задачи")
        change(
            c,
            """UPDATE tasks SET title=:title,result=:result,stage=:stage,person=:person,due=:due,
                    status=:status,critical=:critical WHERE id=:id""",
            **fields,
            id=data.id,
        )
        tid = data.id
        labels = {
            "work": "В работе",
            "plan": "В плане",
            "done": "Готово",
            "cancelled": "Исключена из объёма",
        }
        desc = labels[data.status]
        if old["due"] != fields["due"]:
            notify(
                c,
                p,
                user["id"],
                f"Срок задачи «{data.title}»: {old['due']} → {fields['due']}",
                f"tasks?task={tid}",
                kind="schedule",
            )
    else:
        if data.due is None or not fields["result"]:
            fail(422, "Укажите срок и ожидаемый результат задачи")
        tid = put(c, "tasks", project=p, **fields)
        desc = "Добавлена в объём проекта"
    notify(c, p, user["id"], f"{data.title} · {desc}", f"tasks?task={tid}")
    return {"id": tid}


class Publication(BaseModel):
    file: int | None = None
    name: Short
    category: Literal["Дизайн", "Документы", "Отчёты"]
    task: int | None = None
    label: Short
    description: Body
    content: str = Field(max_length=7_000_000)
    assignee: int | None = None
    due: date | None = None


@router.post("/projects/{pid}/versions")
def publish(
    data: Publication, project=Depends(staff), user=Depends(identity), c=Depends(db)
):
    p = project["id"]
    if data.task is not None:
        scoped(c, "tasks", p, data.task)
    if data.assignee is not None and (
        not data.due
        or not one(
            c,
            "SELECT user FROM members WHERE project=:p AND user=:u AND role='client'",
            p=p,
            u=data.assignee,
        )
    ):
        fail(422, "Выберите представителя проекта и срок")
    if data.file:
        scoped(c, "files", p, data.file)
        if one(
            c,
            "SELECT id FROM versions WHERE file=:f AND label=:l",
            f=data.file,
            l=data.label,
        ):
            fail(409, "Номер версии уже использован")
    blob, mime = validate_file(data.content)
    if (
        one(c, "SELECT coalesce(sum(length(bytes)),0) n FROM versions")["n"] + len(blob)
        > 512 * 1024 * 1024
    ):
        fail(413, "Хранилище заполнено")
    fid = data.file or put(
        c, "files", project=p, name=data.name, category=data.category, task=data.task
    )
    change(
        c,
        "UPDATE requests SET status='superseded' WHERE status='pending' AND version IN (SELECT id FROM versions WHERE file=:f)",
        f=fid,
    )
    vid = put(
        c,
        "versions",
        file=fid,
        label=data.label,
        description=data.description,
        author=user["name"],
        updated=today(project["timezone"]).isoformat(),
        mime=mime,
        bytes=blob,
    )
    if data.assignee is not None:
        put(
            c, "requests", version=vid, assignee=data.assignee, due=data.due.isoformat()
        )
    notify(
        c,
        p,
        user["id"],
        f"Новая версия · {data.name} {data.label}",
        f"{'approvals' if data.assignee else 'files'}?version={vid}",
    )
    return {"id": vid}


@router.get("/projects/{pid}/members")
def members(project=Depends(staff), c=Depends(db)):
    return rows(
        c,
        """SELECT u.id,u.name,u.email,m.role FROM members m JOIN users u ON u.id=m.user
                      WHERE m.project=:p""",
        p=project["id"],
    )


class NewProject(BaseModel):
    name: Short
    release: date


@router.post("/projects")
def new_project(data: NewProject, user=Depends(admin), c=Depends(db)):
    return {"id": put(c, "projects", **data.model_dump(mode="json"))}


class Membership(BaseModel):
    email: Short
    name: Short
    role: Literal["viewer", "client", "manager", "revoke"]


@router.post("/projects/{pid}/members")
def membership(
    data: Membership, project=Depends(access), user=Depends(admin), c=Depends(db)
):
    from consultant.contact import valid_email

    email = data.email.casefold()
    if not valid_email(email):
        fail(422, "Проверьте адрес почты")
    u = one(c, "SELECT id FROM users WHERE email=:e", e=email)
    if data.role == "revoke":
        if u:
            change(
                c,
                "DELETE FROM members WHERE project=:p AND user=:u",
                p=project["id"],
                u=u["id"],
            )
    else:
        uid = u["id"] if u else put(c, "users", email=email, name=data.name)
        change(
            c,
            """INSERT INTO members VALUES(:p,:u,:r) ON CONFLICT(project,user) DO UPDATE SET role=:r""",
            p=project["id"],
            u=uid,
            r=data.role,
        )
    put(
        c,
        "events",
        project=project["id"],
        actor=user["id"],
        kind="access",
        body=f"{email} · {data.role}",
        target="manage",
        stamp=stamp(),
    )
    return {"ok": True}


class Person(BaseModel):
    name: Short
    title: Short
    area: Short


@router.post("/projects/{pid}/people")
def person(data: Person, project=Depends(staff), c=Depends(db)):
    return {"id": put(c, "people", project=project["id"], **data.model_dump())}
