import base64
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
import uuid
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pypdf import PdfReader
from consultant.main import create_app
from cabinet.cli import seed
from cabinet.db import transaction, one, change
from cabinet.auth import make_link
from cabinet.project import progress

ROOT = "/api/cabinet"
PROJECT = ROOT + "/projects/1"
PASSWORD = "Fixture-password-2026"


@pytest.fixture
def sessions(tmp_path, monkeypatch):
    monkeypatch.setenv("CABINET_DB", str(tmp_path / "test.sqlite3"))
    monkeypatch.setenv("ENVIRONMENT", "test")
    monkeypatch.setenv("CABINET_DEMO_DATE", "2026-12-11")
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    command.upgrade(config, "head")
    command.upgrade(config, "head")
    seed(PASSWORD)
    seed(PASSWORD)
    app = create_app()

    def login(role):
        c = TestClient(app, headers={"X-Cabinet-Request": "1"})
        assert (
            c.post(
                ROOT + "/login",
                json={"email": role + "@demo.test", "password": PASSWORD},
            ).status_code
            == 200
        )
        c.headers["X-CSRF-Token"] = c.get(ROOT + "/me").json()["csrf"]
        return c

    return login


def test_empty_scope_and_rounding():
    assert progress([])["percent"] is None
    assert progress(
        [{"status": "done"}] + [{"status": "plan"}] * 7 + [{"status": "cancelled"}]
    ) == dict(done=1, total=8, percent=13)


def test_approval_cycle(sessions):
    client, manager = sessions("client"), sessions("manager")

    def read(c=None):
        return (c or client).get(PROJECT).json()

    def count(d):
        return sum(v["status"] == "pending" for v in d["versions"])

    d = read()
    assert d["progress"] == dict(done=34, total=50, percent=68)
    assert d["stages"][2]["percent"] == 75 and count(d) == 2
    v = d["versions"][0]
    url = PROJECT + f"/versions/{v['id']}"
    assert (
        client.post(
            url + "/decision", json={"status": "revision", "comment": " "}
        ).status_code
        == 422
    )
    comment = "Добавьте сравнение менеджеров"
    assert client.post(
        url + "/decision", json={"status": "revision", "comment": comment}
    ).is_success
    assert read(manager)["versions"][0]["comment"] == comment
    assert count(read()) == 1 and read()["progress"]["percent"] == 68
    material = client.get(url + "?download=true")
    assert (
        material.content.startswith(b"\x89PNG")
        and "attachment" in material.headers["content-disposition"]
    )
    publication = dict(
        file=v["file"],
        name=v["name"],
        category=v["category"],
        label="v2.1",
        description=comment,
        assignee=v["assignee"],
        due="2026-12-16",
        content=base64.b64encode(material.content).decode(),
    )
    new = manager.post(PROJECT + "/versions", json=publication)
    assert new.is_success, new.text
    assert count(read()) == 2
    assert (
        client.post(url + "/decision", json={"status": "approved"}).status_code == 409
    )
    second = sessions("client")

    def decide(c):
        return c.post(
            PROJECT + f"/versions/{new.json()['id']}/decision",
            json={"status": "approved"},
        ).status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(decide, [client, second])) == [200, 409]
    assert count(read()) == 1
    assert [(x["label"], x["status"]) for x in read()["versions"][:2]] == [
        ("v2.1", "approved"),
        ("v2.0", "revision"),
    ]
    task = next(t for t in d["tasks"] if t["id"] == v["task"])
    assert manager.post(PROJECT + "/tasks", json={**task, "status": "done"}).is_success
    assert client.post(ROOT + "/logout").is_success
    assert client.get(PROJECT).status_code == 401
    client = sessions("client")
    assert read()["progress"] == dict(done=35, total=50, percent=70)
    assert read()["stages"][2]["percent"] == 79
    report = PdfReader(BytesIO(client.get(PROJECT + "/report").content))
    text = " ".join(p.extract_text() for p in report.pages)
    assert all(
        s in text
        for s in ["Nexus CRM", "35 из 50 задач", "70%", "19 из 24", "Спецификация API"]
    )


def test_membership_and_scope(sessions):
    other, viewer, admin, client = (
        sessions("other"),
        sessions("viewer"),
        sessions("admin"),
        sessions("client"),
    )
    d = viewer.get(PROJECT).json()
    v = d["versions"][0]
    url = PROJECT + f"/versions/{v['id']}"
    for path in (PROJECT, url, url + "?download=true", PROJECT + "/report"):
        assert other.get(path).status_code == 404
    assert other.post(url + "/decision", json={"status": "approved"}).status_code == 404
    assert viewer.get(url).is_success
    assert (
        viewer.post(url + "/decision", json={"status": "approved"}).status_code == 403
    )
    assert viewer.post(PROJECT + "/tasks", json=d["tasks"][0]).status_code == 403
    assert (
        viewer.post(
            PROJECT + "/messages", json={"body": "Вопрос", "nonce": str(uuid.uuid4())}
        ).status_code
        == 403
    )
    msg = {
        "body": "Вопрос к задаче",
        "task": d["tasks"][0]["id"],
        "nonce": str(uuid.uuid4()),
    }
    assert other.post(ROOT + "/projects/2/messages", json=msg).status_code == 404
    for _ in range(2):
        assert client.post(PROJECT + "/messages", json=msg).is_success
    assert len(client.get(PROJECT).json()["messages"]) == 1
    assert admin.post(
        PROJECT + "/members",
        json=dict(name="Заказчик", email="client@demo.test", role="revoke"),
    ).is_success
    assert (
        client.get(url).status_code == 404
        and client.get(PROJECT + "/report").status_code == 404
    )


def test_activation_csrf_and_session_expiry(sessions):
    c = sessions("client")
    assert (
        c.post(ROOT + "/logout", headers={"X-CSRF-Token": "invalid"}).status_code == 403
    )
    with transaction(True) as db:
        uid = one(db, "SELECT id FROM users WHERE email='client@demo.test'")["id"]
        token = make_link(db, uid).split("=")[-1]
    payload = {"token": token, "password": "New-fixture-password"}
    assert c.post(ROOT + "/activate", json=payload).is_success
    assert c.post(ROOT + "/activate", json=payload).status_code == 410
    assert c.get(PROJECT).status_code == 401
    c = sessions("manager")
    with transaction(True) as db:
        change(db, "UPDATE sessions SET expires=0")
    assert c.get(PROJECT).status_code == 401


def test_planning_calendar_and_file_validation(sessions):
    manager, client = sessions("manager"), sessions("client")
    data = manager.get(PROJECT).json()
    task = next(t for t in data["tasks"] if t["status"] == "work")
    assert manager.post(
        PROJECT + "/tasks", json={**task, "critical": True, "due": "2026-12-10"}
    ).is_success
    assert client.get(PROJECT).json()["risk"] == task["title"]
    assert manager.post(
        PROJECT + "/schedule", json={"release": "2026-12-25", "forecast": "2027-01-11"}
    ).is_success
    assert client.get(PROJECT).json()["risk"] == "Прогноз позже согласованного релиза"
    assert manager.post(
        PROJECT + "/stages",
        json={
            "name": "Поддержка",
            "start": "2026-12-26",
            "end": "2027-01-11",
            "main": True,
        },
    ).is_success
    updated = client.get(PROJECT).json()
    assert [s["name"] for s in updated["stages"] if s["main"]] == ["Поддержка"]
    assert manager.post(
        PROJECT + "/tasks", json={**task, "status": "cancelled"}
    ).is_success
    assert client.get(PROJECT).json()["progress"]["total"] == 49
    v = data["versions"][0]
    payload = dict(
        name=v["name"],
        category=v["category"],
        file=v["file"],
        label="v2.1",
        description="Новый экспорт",
        content=base64.b64encode(b"wrong format").decode(),
    )
    assert manager.post(PROJECT + "/versions", json=payload).status_code == 422
    assert len(client.get(PROJECT).json()["versions"]) == len(data["versions"])
    assert (
        manager.post(
            PROJECT + "/versions", json={**payload, "assignee": -1}
        ).status_code
        == 422
    )


def test_backup_and_access_link_expiry(sessions, tmp_path):
    import sqlite3
    from cabinet.operations import backup

    c = sessions("client")
    with transaction(True) as db:
        uid = one(db, "SELECT id FROM users WHERE email='client@demo.test'")["id"]
        token = make_link(db, uid).split("=")[-1]
        change(db, "UPDATE links SET expires=0")
    assert (
        c.post(
            ROOT + "/activate", json={"token": token, "password": PASSWORD}
        ).status_code
        == 410
    )
    dst = tmp_path / "snapshot.sqlite3"
    backup(dst)
    with sqlite3.connect(dst) as restored:
        assert restored.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert restored.execute("SELECT count(*) FROM tasks").fetchone() == (50,)
        assert (
            restored.execute(
                "SELECT bytes FROM versions WHERE mime='image/png' LIMIT 1"
            )
            .fetchone()[0]
            .startswith(b"\x89PNG")
        )


def test_access_administration_and_login_limit(sessions):
    admin = sessions("admin")
    manager = sessions("manager")
    viewer = sessions("viewer")
    new = admin.post(
        ROOT + "/projects", json={"name": "Новый проект", "release": "2027-01-15"}
    )
    assert new.is_success
    url = ROOT + "/projects/" + str(new.json()["id"])
    assert manager.get(url).status_code == 404
    assert viewer.get(url).status_code == 404
    assert admin.post(
        url + "/members",
        json={"name": "Менеджер", "email": "manager@demo.test", "role": "manager"},
    ).is_success
    assert manager.get(url).is_success
    assert (
        manager.post(
            url + "/members",
            json={"name": "Читатель", "email": "viewer@demo.test", "role": "viewer"},
        ).status_code
        == 403
    )
    assert admin.post(
        url + "/members",
        json={"name": "Читатель", "email": "viewer@demo.test", "role": "viewer"},
    ).is_success
    assert viewer.get(url).json()["progress"]["percent"] is None
    assert admin.post(
        url + "/members",
        json={"name": "Читатель", "email": "viewer@demo.test", "role": "revoke"},
    ).is_success
    assert viewer.get(url).status_code == 404
    for _ in range(10):
        assert (
            viewer.post(
                ROOT + "/login",
                json={"email": "viewer@demo.test", "password": "incorrect"},
            ).status_code
            == 401
        )
    assert (
        viewer.post(
            ROOT + "/login", json={"email": "viewer@demo.test", "password": PASSWORD}
        ).status_code
        == 429
    )


def test_pdf_preview(sessions):
    client = sessions("client")
    url = PROJECT + "/versions/3"
    preview = client.get(url + "?page=1")
    assert preview.is_success and preview.content.startswith(b"\x89PNG")
    assert preview.headers["x-page-count"] == "1"
    assert client.get(url + "?page=2").status_code == 404
    assert sessions("other").get(url + "?page=1").status_code == 404


def test_manager_inbox_routes_messages_to_the_selected_customer(sessions):
    client, manager, other, admin = (
        sessions(role) for role in ("client", "manager", "other", "admin")
    )
    uid = client.get(ROOT + "/me").json()["id"]
    other_id = other.get(ROOT + "/me").json()["id"]
    manager_id = manager.get(ROOT + "/me").json()["id"]
    assert admin.post(
        PROJECT + "/members",
        json={"email": "other@demo.test", "name": "Иван Белов", "role": "client"},
    ).is_success

    def send(session, body, customer=None, project=PROJECT):
        return session.post(
            project + "/messages",
            json={"body": body, "customer": customer, "nonce": str(uuid.uuid4())},
        )

    assert send(client, "Вопрос А").is_success
    assert send(other, "Вопрос Б").is_success
    assert send(manager, "Без получателя").status_code == 403
    assert send(manager, "Себе", manager_id).status_code == 403
    assert send(manager, "Ответ А", uid).is_success
    assert send(other, "Другому клиенту", uid).status_code == 403

    def history(session, customer=None, project=PROJECT):
        params = {"customer": customer} if customer else {}
        return session.get(project + "/messages", params=params)

    assert [m["body"] for m in history(client).json()] == ["Вопрос А", "Ответ А"]
    assert [m["body"] for m in history(other).json()] == ["Вопрос Б"]
    assert [m["body"] for m in history(manager, uid).json()] == ["Вопрос А", "Ответ А"]
    assert history(manager, uid, ROOT + "/projects/2").status_code == 403
    assert history(other, uid).status_code == 403
    assert other.get(ROOT + "/inbox").json() == []
    listing = manager.get(ROOT + "/inbox").json()
    assert {(t["project_id"], t["customer"]) for t in listing} == {
        (1, uid),
        (1, other_id),
        (2, other_id),
    }
    assert not any(
        n["body"].startswith("Сообщение") for n in other.get(PROJECT).json()["notices"]
    )


def test_tracker_sync_is_scoped_and_preserves_local_task_fields(sessions, monkeypatch):
    import httpx
    from cabinet.tracker import sync_once, tracker_headers

    monkeypatch.setenv("TRACKER_OAUTH_TOKEN", "test-token")
    monkeypatch.setenv("TRACKER_ORG_ID", "test-org")
    admin, manager, client = (sessions(role) for role in ("admin", "manager", "client"))
    stage = manager.get(PROJECT).json()["stages"][2]["id"]
    binding = {"queue": "CUSTOMER", "stage": stage}
    assert manager.post(PROJECT + "/tracker", json=binding).status_code == 403
    assert client.get(PROJECT + "/tracker").status_code == 403
    assert admin.post(ROOT + "/projects/2/tracker", json=binding).status_code == 422
    assert admin.post(PROJECT + "/tracker", json=binding).is_success
    assert "test-token" not in manager.get(PROJECT + "/tracker").text
    assert client.post(PROJECT + "/tracker/sync").status_code == 403

    def issue(number, **fields):
        return {
            "id": f"issue-{number}",
            "key": f"CUSTOMER-{number}",
            "queue": {"key": "CUSTOMER"},
            "summary": f"Задача {number}",
            "status": {"key": "open"},
            "description": "Internal description",
            **fields,
        }

    def pages(request):
        assert request.url.host == "api.tracker.yandex.net"
        assert request.headers["Authorization"] == "OAuth test-token"
        assert request.headers["X-Org-ID"] == "test-org"
        assert request.url.path == "/v3/issues/_search"
        assert request.content == b'{"queue":"CUSTOMER"}'
        if request.url.params.get("id") == "page-2":
            return httpx.Response(
                200,
                json=[
                    issue(
                        2,
                        statusType={"key": "inProgress"},
                        assignee={"display": "Анна Волкова"},
                    )
                ],
            )
        return httpx.Response(
            200,
            json=[issue(1, deadline="2026-12-20")],
            headers={
                "Link": '<https://api.tracker.yandex.net/v3/issues/_search?id=page-2>; rel="next"'
            },
        )

    assert sync_once(tracker_headers(), httpx.MockTransport(pages))
    snapshot = client.get(PROJECT).json()
    assert snapshot["progress"]["total"] == 52
    tasks = {t["tracker_key"]: t for t in snapshot["tasks"] if t["tracker_key"]}
    first, second = tasks["CUSTOMER-1"], tasks["CUSTOMER-2"]
    assert (first["stage"], first["due"], first["status"], first["result"]) == (
        stage,
        "2026-12-20",
        "plan",
        "",
    )
    assert (second["status"], second["tracker_assignee"], second["late"]) == (
        "work",
        "Анна Волкова",
        False,
    )
    assert manager.post(
        PROJECT + "/tasks",
        json={**first, "result": "Текст для клиента", "status": "done"},
    ).is_success
    assert manager.post(PROJECT + "/tracker/sync").is_success

    def updated(request):
        return httpx.Response(
            200,
            json=[issue(1, summary="Обновлённая задача", statusType={"key": "done"})],
        )

    assert sync_once(tracker_headers(), httpx.MockTransport(updated))
    snapshot = client.get(PROJECT).json()
    imported = [t for t in snapshot["tasks"] if t["tracker_key"]]
    assert len(imported) == 1
    assert (
        imported[0]["id"],
        imported[0]["title"],
        imported[0]["result"],
        imported[0]["status"],
    ) == (first["id"], "Обновлённая задача", "Текст для клиента", "done")
    assert snapshot["progress"]["total"] == 51
    assert snapshot["progress"]["done"] == 35

    assert manager.post(PROJECT + "/tracker/sync").is_success
    assert sync_once(
        tracker_headers(), httpx.MockTransport(lambda request: httpx.Response(503))
    )
    assert client.get(PROJECT).json()["progress"] == snapshot["progress"]
    assert manager.get(PROJECT + "/tracker").json()["binding"]["error"]
