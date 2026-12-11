import os
import sqlite3
import smtplib
import ssl
from pathlib import Path
from contextlib import closing
from email.message import EmailMessage
from .db import engine, one, transaction
from .auth import make_link


def backup(destination):
    """SQLite online backup includes the published binary versions."""
    dest = Path(destination).resolve()
    source = Path(engine().url.database)
    if not source.is_file():
        raise SystemExit("Cabinet database does not exist")
    fd = os.open(dest, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    try:
        with (
            closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as src,
            closing(sqlite3.connect(dest)) as out,
        ):
            src.backup(out)
            if out.execute("PRAGMA quick_check").fetchone() != ("ok",):
                raise ValueError("Backup verification failed")
    except BaseException:
        dest.unlink(missing_ok=True)
        raise


def send_access(email):
    from consultant.config import load_settings
    from consultant.contact import valid_email

    cfg = load_settings()
    if (
        not cfg.smtp_host
        or not cfg.valid_origin
        or not valid_email(cfg.smtp_from)
        or not valid_email(email)
    ):
        raise SystemExit("Configure SMTP and SITE_ORIGIN before sending")
    with transaction(True) as c:
        user = one(c, "SELECT id FROM users WHERE email=:e", e=email)
        if not user:
            raise SystemExit("Unknown user")
        link = make_link(c, user["id"])
    message = EmailMessage()
    message["From"] = cfg.smtp_from
    message["To"] = email
    message["Subject"] = "Доступ в личный кабинет LYASKOVSKY"
    message.set_content(
        "Установите пароль по одноразовой ссылке. Она действует один час.\n\n"
        + cfg.site_origin
        + link
    )
    context = ssl.create_default_context()
    smtp = (
        smtplib.SMTP_SSL(cfg.smtp_host, cfg.smtp_port, context=context, timeout=10)
        if cfg.smtp_port == 465
        else smtplib.SMTP(cfg.smtp_host, cfg.smtp_port, timeout=10)
    )
    with smtp:
        if cfg.smtp_port != 465:
            smtp.starttls(context=context)
        if cfg.smtp_user:
            smtp.login(cfg.smtp_user, cfg.smtp_password.get_secret_value())
        smtp.send_message(message)
