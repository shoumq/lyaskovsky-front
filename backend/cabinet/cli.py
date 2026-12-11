"""Local operations. All commands use the database selected by CABINET_DB."""

import argparse
import getpass
import os
from io import BytesIO
from pathlib import Path
from alembic.config import Config
from alembic import command
from PIL import Image, ImageDraw, ImageFont
from .auth import hasher, make_link
from .db import transaction, one, put, local
from .operations import backup, send_access
from .materials import pdf, font_path


def analytics_export():
    image = Image.new("RGB", (1080, 520), "#f0edfc")
    d = ImageDraw.Draw(image)

    def box(rect, color):
        d.rounded_rectangle(rect, radius=12, fill=color)

    def label(x, y, s, size=18, color="#211d2a"):
        d.text((x, y), s, font=ImageFont.truetype(font_path(), size), fill=color)

    box((18, 18, 1062, 502), "#f9f9fd")
    box((25, 25, 218, 495), "white")
    label(45, 48, "◈  Nexus CRM", 22)
    for i, s in enumerate(("Аналитика", "Сделки", "Клиенты", "Задачи", "Настройки")):
        if not i:
            box((33, 93, 202, 131), "#eee7fd")
        label(48, 100 + 49 * i, s, 18)
    label(250, 38, "Аналитика", 32)
    label(692, 49, "Все менеджеры     ·     3 месяца", 17)
    for i, (s, v) in enumerate(
        [("Выручка", "12,4 млн ₽"), ("Сделки", "328"), ("Конверсия", "24,7%")]
    ):
        x = 250 + 266 * i
        box((x, 107, x + 248, 206), "white")
        label(x + 16, 122, s)
        label(x + 16, 151, v, 31)
    box((250, 229, 1035, 478), "white")
    label(270, 245, "Выручка", 21)
    for i in range(4):
        y = 296 + i * 40
        d.line((339, y, 1008, y), fill="#e6e3eb")
        label(268, y - 7, str(14 - i * 2) + " млн", 14)
    points = [
        (340, 417),
        (420, 405),
        (500, 385),
        (610, 375),
        (710, 353),
        (817, 334),
        (910, 328),
        (1005, 304),
    ]
    d.polygon(points + [(1005, 429), (340, 429)], fill="#e6dcff")
    d.line(points, fill="#6835f6", width=4)
    for x, y in points[1::2]:
        d.ellipse(
            (x - 5, y - 5, x + 5, y + 5), fill="white", outline="#6835f6", width=2
        )
    for x, s in [(360, "Сен"), (630, "Окт"), (895, "Ноя")]:
        label(x, 442, s, 15)
    out = BytesIO()
    image.save(out, "PNG")
    return out.getvalue()


def seed(password):
    if not local():
        raise SystemExit("Demo requires ENVIRONMENT=development or test")
    if len(password) < 12:
        raise SystemExit("At least 12 characters")
    with transaction(True) as c:
        if one(c, "SELECT id FROM projects WHERE name='Nexus CRM'"):
            return
        if one(c, "SELECT id FROM projects LIMIT 1") or one(
            c, "SELECT id FROM users LIMIT 1"
        ):
            raise SystemExit("Use an empty demo database")
        h = hasher.hash(password)
        users = {
            key: put(
                c,
                "users",
                email=key + "@demo.test",
                name=name,
                hash=h,
                admin=int(key == "admin"),
            )
            for key, name in [
                ("client", "Алексей Орлов"),
                ("manager", "Анна Волкова"),
                ("viewer", "Ольга Смирнова"),
                ("other", "Иван Белов"),
                ("admin", "Администратор"),
            ]
        }
        p = put(c, "projects", name="Nexus CRM", release="2026-12-25")
        second = put(c, "projects", name="Атлас", release="2027-02-15")
        for project, key, role in [
            (p, "client", "client"),
            (p, "manager", "manager"),
            (p, "viewer", "viewer"),
            (second, "other", "client"),
            (second, "manager", "manager"),
        ]:
            put(c, "members", project=project, user=users[key], role=role)
        team = [
            put(c, "people", project=p, name=n, title=t, area=a)
            for n, t, a in [
                ("Максим Соколов", "Backend-разработчик", "API и интеграция с 1С"),
                ("Илья Морозов", "Frontend-разработчик", "Интерфейс и аналитика"),
                ("Мария Кузнецова", "Продуктовый дизайнер", "Макеты и дизайн-система"),
                ("Олег Зайцев", "QA-инженер", "Тестирование и приёмка"),
            ]
        ]
        opened = []
        for name, start, end, done, total in [
            ("Аналитика", "10-23", "11-03", 6, 6),
            ("Дизайн", "10-30", "11-17", 10, 10),
            ("Разработка", "11-14", "12-17", 18, 24),
            ("Тестирование", "12-14", "12-23", 0, 7),
            ("Запуск", "12-21", "12-25", 0, 3),
        ]:
            dev = name == "Разработка"
            sid = put(
                c,
                "stages",
                project=p,
                name=name,
                start="2026-" + start,
                end="2026-" + end,
                main=dev,
            )
            for i in range(total):
                title = f"{name} · {i + 1:02}"
                due = "2026-" + end
                who = team[
                    2
                    if name in ("Аналитика", "Дизайн")
                    else 3
                    if name == "Тестирование"
                    else i % 2
                ]
                status = "done" if i < done else "plan"
                if dev and i >= done:
                    title, day, k = [
                        ("Интеграция с 1С", 12, 0),
                        ("Дашборд аналитики", 15, 1),
                        ("Настройка API", 16, 0),
                        ("Импорт клиентов", 16, 0),
                        ("Виджеты конверсии", 17, 1),
                        ("Почтовые уведомления", 17, 1),
                    ][i - done]
                    due = f"2026-12-{day}"
                    who = team[k]
                    status = "work" if i < done + 3 else "plan"
                tid = put(
                    c,
                    "tasks",
                    project=p,
                    stage=sid,
                    title=title,
                    due=due,
                    status=status,
                    person=who,
                    result=(
                        "График выручки и фильтры по менеджерам доступны в разделе аналитики."
                        if title == "Дашборд аналитики"
                        else title + " — результат проверен командой и готов к приёмке."
                    ),
                )
                if dev and i >= done:
                    opened.append(tid)
        for i, (name, category, version, day, status) in enumerate(
            [
                ("Макеты аналитики", "Дизайн", "v2.0", "12-11", "pending"),
                ("Спецификация API", "Документы", "v1.2", "12-10", "pending"),
                ("Отчёт за неделю", "Отчёты", "v1.0", "12-04", "ready"),
                ("План разработки", "Документы", "v1.0", "11-02", "approved"),
                ("Требования к проекту", "Документы", "v1.0", "10-30", "approved"),
            ]
        ):
            fid = put(
                c,
                "files",
                project=p,
                name=name,
                category=category,
                task=opened[i + 1] if i < 2 else None,
            )
            blob = (
                analytics_export()
                if i == 0
                else pdf(
                    name,
                    [
                        "Nexus CRM",
                        version,
                        "Материал проектной команды",
                        name + " для разработки и приёмки сервиса.",
                    ],
                )
            )
            for ver in ["v1.0", version] if i == 0 else [version]:
                old = ver != version
                vid = put(
                    c,
                    "versions",
                    file=fid,
                    label=ver,
                    author="Мария Кузнецова" if not i else "Анна Волкова",
                    updated="2026-" + ("11-18" if old else day),
                    description="Первоначальная компоновка дашборда."
                    if old
                    else "Обновили график выручки и фильтры по менеджерам."
                    if not i
                    else "Опубликован материал для проверки.",
                    mime="image/png" if not i else "application/pdf",
                    bytes=blob,
                )
                s = "approved" if old else status
                if s != "ready":
                    put(
                        c,
                        "requests",
                        version=vid,
                        assignee=users["client"],
                        due="2026-12-" + ("14" if not i else "15"),
                        status=s,
                        actor=users["client"] if s == "approved" else None,
                        decided="2026-" + ("11-18" if old else day) + "T12:00:00Z"
                        if s == "approved"
                        else None,
                    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action", choices=["migrate", "demo", "admin", "link", "send-access", "backup"]
    )
    parser.add_argument(
        "argument", nargs="?", help="Email address or new backup filename"
    )
    args = parser.parse_args()
    if args.action == "backup":
        if not args.argument:
            parser.error("New backup filename required")
        backup(args.argument)
    elif args.action == "send-access":
        if not args.argument:
            parser.error("Email required")
        send_access(args.argument.casefold())
    elif args.action == "migrate":
        command.upgrade(
            Config(str(Path(__file__).resolve().parents[1] / "alembic.ini")), "head"
        )
    elif args.action == "demo":
        seed(os.getenv("CABINET_DEMO_PASSWORD") or getpass.getpass("Демопароль: "))
    else:
        if not args.argument:
            parser.error("email required")
        with transaction(True) as c:
            email = args.argument.casefold()
            if args.action == "admin":
                password = getpass.getpass("Пароль администратора: ")
                if len(password) < 12:
                    parser.error("At least 12 characters")
                put(
                    c,
                    "users",
                    name="Администратор",
                    email=email,
                    hash=hasher.hash(password),
                    admin=1,
                )
            else:
                if not local():
                    parser.error("Use send-access in production")
                u = one(c, "SELECT id FROM users WHERE email=:e", e=email)
                if not u:
                    parser.error("Unknown user")
                print(make_link(c, u["id"]))


if __name__ == "__main__":
    main()
