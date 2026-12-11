import hashlib
import secrets
import time
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, StringConstraints
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from .db import transaction, one, rows, change, put, local

router = APIRouter(prefix="/api/cabinet")
hasher = PasswordHasher(memory_cost=19456, time_cost=2, parallelism=1)
dummy = hasher.hash(secrets.token_hex(32))
Short = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=180)
]
Body = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)
]
COOKIE = "cabinet_session"


def fail(status, message):
    raise HTTPException(status, message)


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def db(request: Request):
    with transaction(request.method != "GET") as c:
        yield c


def identity(request: Request, c=Depends(db)):
    user = one(
        c,
        """SELECT u.id,u.email,u.name,u.admin,s.csrf FROM sessions s JOIN users u ON u.id=s.user
                       WHERE s.token=:token AND s.expires>:now""",
        token=digest(request.cookies.get(COOKIE, "")),
        now=int(time.time()),
    )
    if not user:
        fail(401, "Войдите в кабинет")
    if request.method != "GET" and not secrets.compare_digest(
        request.headers.get("x-csrf-token", ""), user["csrf"]
    ):
        fail(403, "Обновите страницу и повторите действие")
    return user


def access(pid: int, user=Depends(identity), c=Depends(db)):
    project = one(
        c,
        """SELECT p.*, m.role FROM projects p LEFT JOIN members m ON m.project=p.id AND m.user=:u
                         WHERE p.id=:p AND (:admin OR m.user IS NOT NULL)""",
        p=pid,
        u=user["id"],
        admin=user["admin"],
    )
    if not project:
        fail(404, "Проект недоступен")
    if user["admin"]:
        project["role"] = "admin"
    return project


def staff(project=Depends(access)):
    if project["role"] not in ("manager", "admin"):
        fail(403, "Требуются права менеджера")
    return project


def admin(user=Depends(identity)):
    if not user["admin"]:
        fail(403, "Требуются права администратора")
    return user


class Credentials(BaseModel):
    email: Short
    password: str = Field(min_length=1, max_length=256)


class Activation(BaseModel):
    token: str = Field(min_length=32, max_length=128)
    password: str = Field(min_length=12, max_length=256)


def browser_action(request):
    if request.headers.get("x-cabinet-request") != "1":
        fail(403, "Откройте форму входа")


@router.post("/login")
def login(data: Credentials, request: Request, response: Response):
    browser_action(request)
    now = int(time.time())
    email = data.email.casefold()
    from consultant.http import source_ip

    settings = getattr(request.app.state, "settings", None)
    ip = source_ip(request, settings) if settings else request.client.host
    ip_key = digest("ip:" + ip)
    # Count before verifying. Failed logins must survive the error response.
    with transaction(True) as c:
        change(c, "DELETE FROM attempts WHERE since<=:t", t=now - 900)
        for key, limit in [
            (digest(email), 10),
            (ip_key, 60),
        ]:
            attempt = one(c, "SELECT count FROM attempts WHERE key=:k", k=key)
            if attempt and attempt["count"] >= limit:
                fail(429, "Повторите вход через 15 минут")
            change(
                c,
                """INSERT INTO attempts VALUES(:k,1,:t)
                          ON CONFLICT(key) DO UPDATE SET count=count+1""",
                k=key,
                t=now,
            )
        u = one(c, "SELECT * FROM users WHERE email=:email", email=email)
    try:
        hasher.verify((u and u["hash"]) or dummy, data.password)
    except VerificationError:
        fail(401, "Проверьте почту и пароль")
    token = secrets.token_urlsafe(48)
    with transaction(True) as c:
        if not one(
            c, "SELECT id FROM users WHERE id=:u AND hash=:h", u=u["id"], h=u["hash"]
        ):
            fail(401, "Повторите вход")
        change(
            c,
            "DELETE FROM sessions WHERE expires<=:t OR token=:old",
            t=now,
            old=digest(request.cookies.get(COOKIE, "")),
        )
        put(
            c,
            "sessions",
            token=digest(token),
            user=u["id"],
            csrf=secrets.token_urlsafe(32),
            expires=now + 43200,
        )
        change(c, "DELETE FROM attempts WHERE key=:k", k=digest(email))
        change(c, "UPDATE attempts SET count=max(count-1,0) WHERE key=:k", k=ip_key)
    response.set_cookie(
        COOKIE,
        token,
        httponly=True,
        secure=not local(),
        samesite="strict",
        path="/api/cabinet",
        max_age=43200,
    )
    return {"ok": True}


@router.get("/session")
def session_state(request: Request, c=Depends(db)):
    active = one(
        c,
        "SELECT 1 FROM sessions WHERE token=:t AND expires>:now",
        t=digest(request.cookies.get(COOKIE, "")),
        now=int(time.time()),
    )
    return {"authenticated": bool(active)}


@router.get("/me")
def me(user=Depends(identity), c=Depends(db)):
    return {
        **user,
        "projects": rows(
            c,
            """SELECT p.id,p.name FROM projects p LEFT JOIN members m
        ON m.project=p.id AND m.user=:u WHERE :admin OR m.user IS NOT NULL ORDER BY p.id""",
            u=user["id"],
            admin=user["admin"],
        ),
    }


@router.post("/logout")
def logout(request: Request, response: Response, user=Depends(identity), c=Depends(db)):
    change(
        c,
        "DELETE FROM sessions WHERE token=:t",
        t=digest(request.cookies.get(COOKIE, "")),
    )
    response.delete_cookie(COOKIE, path="/api/cabinet")
    return {"ok": True}


def make_link(c, uid):
    token = secrets.token_urlsafe(40)
    change(c, "DELETE FROM links WHERE user=:u", u=uid)
    put(c, "links", token=digest(token), user=uid, expires=int(time.time()) + 3600)
    return "/cabinet/login#token=" + token


@router.post("/activate")
def activate(data: Activation, request: Request, c=Depends(db)):
    browser_action(request)
    row = one(
        c,
        "SELECT user FROM links WHERE token=:t AND expires>:now",
        t=digest(data.token),
        now=int(time.time()),
    )
    if not row:
        fail(410, "Ссылка уже использована или истекла")
    change(
        c,
        "UPDATE users SET hash=:h WHERE id=:u",
        h=hasher.hash(data.password),
        u=row["user"],
    )
    for table in ("links", "sessions"):
        change(c, f"DELETE FROM {table} WHERE user=:u", u=row["user"])
    return {"ok": True}
