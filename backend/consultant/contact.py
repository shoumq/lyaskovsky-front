import asyncio
import ssl
from email.errors import HeaderParseError, MessageDefect
from email.headerregistry import Address
from email.message import EmailMessage

import aiosmtplib
from fastapi import Request
from pydantic import BaseModel, ConfigDict

from .http import Problem, browser_origin, json_response, parse_body, source_ip


class Inquiry(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = ""
    email: str = ""
    message: str = ""
    website: str = ""
    consent: bool = False


def valid_email(value):
    if len(value) > 254 or any(char.isspace() or ord(char) < 32 or ord(char) == 127 for char in value):
        return False
    try:
        address = Address(addr_spec=value)
        return bool(address.domain and address.username and address.addr_spec == value)
    except (ValueError, TypeError, HeaderParseError, MessageDefect):
        return False


def ready(config):
    return bool(
        config.contact_enabled and config.privacy_published and config.valid_origin
        and config.smtp_host and valid_email(config.smtp_from) and valid_email(config.contact_to)
        and (not config.smtp_user or config.smtp_password.get_secret_value())
    )


async def deliver(config, inquiry):
    message = EmailMessage()
    message["From"] = Address("LYASKOVSKY", addr_spec=config.smtp_from)
    message["To"] = Address(addr_spec=config.contact_to)
    message["Reply-To"] = Address(inquiry.name, addr_spec=inquiry.email)
    message["Subject"] = "Новая заявка с сайта LYASKOVSKY"
    message.set_content(f"Имя: {inquiry.name}\nEmail: {inquiry.email}\n\nЗадача:\n{inquiry.message}\n")
    tls = ssl.create_default_context()
    tls.minimum_version = ssl.TLSVersion.TLSv1_2
    client = aiosmtplib.SMTP(
        hostname=config.smtp_host, port=config.smtp_port, timeout=7, tls_context=tls,
        use_tls=config.smtp_port == 465, start_tls=config.smtp_port != 465,
    )
    try:
        async with asyncio.timeout(12):
            await client.connect()
            if config.smtp_user:
                await client.login(config.smtp_user, config.smtp_password.get_secret_value())
            await client.send_message(message)
        try:
            await client.quit(timeout=1)
        except (aiosmtplib.SMTPException, OSError):
            pass  # The relay has already accepted DATA.
    finally:
        client.close()


async def health(request: Request):
    return json_response({"service": "lyaskovsky-contact", "ready": ready(request.app.state.settings)})


async def submit(request: Request):
    state = request.app.state
    config = state.settings
    if not ready(config):
        raise Problem(503, "contact form disabled")
    browser_origin(request, config)
    if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/json":
        raise Problem(415, "expected JSON")
    if not state.contact_limit.allow(source_ip(request, config)):
        raise Problem(429, "too many requests")
    inquiry = await parse_body(request, Inquiry, 8192)
    if inquiry.website:
        return json_response({"accepted": True})
    inquiry.name = inquiry.name.strip()
    inquiry.email = inquiry.email.strip()
    inquiry.message = inquiry.message.strip()
    if not (
        inquiry.consent and 2 <= len(inquiry.name) <= 80 and 10 <= len(inquiry.message) <= 1500
        and valid_email(inquiry.email) and not any(ord(char) < 32 or ord(char) == 127 for char in inquiry.name)
        and not any(0xD800 <= ord(char) <= 0xDFFF for char in inquiry.name + inquiry.message)
    ):
        raise Problem(422, "invalid form fields")
    try:
        await state.deliver(config, inquiry)
    except (aiosmtplib.SMTPException, OSError, ValueError):
        raise Problem(502, "delivery unavailable") from None
    return json_response({"accepted": True})
