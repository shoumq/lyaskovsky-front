import asyncio
import json
import logging
import re
import sqlite3
from contextlib import aclosing, suppress

from anyio import CancelScope, create_memory_object_stream
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from .context import PriceGuard, safe_text
from .estimate import estimate
from .http import Problem, browser_origin, json_response, parse_body, source_ip
from .market import market_reply
from .models import Brief, Chat, NewSession
from .provider import Usage

router = APIRouter(prefix="/api/ai")
log = logging.getLogger("consultant")
BRIEF_REQUEST = re.compile(
    r"\b(?:сделай\w*|состав\w*|напиш\w*|подготов\w*|сгенерир\w*|собер\w*)"
    r"[^.!?\n]{0,80}\b(?:тз|техническ\w+\s+задани\w*)\b"
    r"|\b(?:write|draft|generate|create)\b[^.!?\n]{0,80}\b(?:spec|specification|sow)\b",
    re.I,
)
MOCK_REPLY = (
    "Для CRM двух клиник я бы начал с единого списка заявок, статусов, ролей и очереди обработки. "
    "В MVP можно включить синхронизацию с 1С для одного согласованного сценария. "
    "Какие сведения должны передаваться между системами и кто сейчас обрабатывает заявки?"
)


def mock_reply(text):
    normalized = text.casefold().strip(" .!?,")
    if normalized in {"привет", "здравствуйте", "добрый день", "доброе утро", "добрый вечер", "hello", "hi"}:
        return "Здравствуйте! Я консультант LYASKOVSKY. Чем могу помочь?"
    if "клиник" in normalized and "crm" in normalized:
        return MOCK_REPLY
    return "Сейчас чат работает в тестовом режиме. Для ответов на произвольные вопросы нужно подключить модель AITUNNEL."


def public_code(code):
    if code.startswith("provider_") or code in {"stream_error", "ai_configuration", "budget_storage"}:
        log.warning("AI destination failure: %s", code)
        return "model_unavailable"
    return code


def check(request):
    state = request.app.state
    browser_origin(request, state.settings)
    if not state.settings.ai_enabled or not state.ai_ready:
        raise Problem(503, "model_unavailable")
    return state


def session_token(request):
    authorization = request.headers.get("authorization", "")
    match = re.fullmatch(r"Bearer ([a-zA-Z0-9_-]{43})", authorization)
    if not match:
        raise Problem(401, "session_required")
    return match[1]


class ChatResponse(StreamingResponse):
    async def stream_response(self, send):
        try:
            await super().stream_response(send)
        finally:
            with CancelScope(shield=True):
                await self.body_iterator.aclose()


def event(name, **data):
    return f"event: {name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.get("/health")
async def health(request: Request):
    state = request.app.state
    return json_response({"enabled": state.settings.ai_enabled, "ready": state.ai_ready,
                          "maxInputChars": state.settings.ai_max_input_chars,
                          "requiresDisclosure": not state.settings.mock})


@router.post("/session")
async def create_session(request: Request):
    state = check(request)
    await parse_body(request, NewSession, 2048)
    if not state.session_limit.allow(source_ip(request, state.settings)):
        raise Problem(429, "rate_limit")
    return json_response({"token": state.sessions.create()}, 201)


@router.delete("/session")
async def delete_session(request: Request):
    state = request.app.state
    browser_origin(request, state.settings)
    state.sessions.delete(session_token(request))
    return json_response({"deleted": True})


def start_action(state, request, session, action_id, tokens, local=False):
    settings = state.settings
    if not state.generation_limit.allow(source_ip(request, settings)):
        raise Problem(429, "rate_limit")
    state.sessions.start(session, action_id)
    try:
        if settings.mock or local:
            return None
        model, output = settings.aitunnel_chat_model, settings.ai_max_output_tokens
        prices = settings.ai_chat_input_rub_per_million, settings.ai_chat_output_rub_per_million
        reservation = state.budget.reserve(model, tokens, output, prices)
        if reservation is None:
            raise Problem(429, "daily_limit")
        return reservation
    except (Problem, sqlite3.Error) as error:
        state.sessions.finish(session)
        if isinstance(error, sqlite3.Error):
            raise Problem(503, "budget_storage") from None
        raise


def finish_action(state, session, reservation, usage):
    try:
        if reservation:
            state.budget.settle(reservation, usage.cost)
    except sqlite3.Error:
        log.warning("AI budget settlement unavailable; reservation retained")
    finally:
        state.sessions.finish(session)


@router.post("/chat")
async def chat(request: Request):
    state = check(request)
    settings = state.settings
    token = session_token(request)
    body = await parse_body(request, Chat)
    text = safe_text(body.text)
    if len(body.text) > settings.ai_max_input_chars or len(text) > settings.ai_max_input_chars:
        raise Problem(422, "input_limit")

    async def generate(sender, completed):
        reservation = None
        started = False
        usage = Usage()
        session = None

        async def send(name, **data):
            await sender.send((name, data))

        try:
            session = state.sessions.get(token)
            messages, tokens = state.context.build(
                session.history, text, body.service, settings.ai_max_context_tokens, settings.ai_max_output_tokens
            )
            previous = session.history[-1][0] if session.history else ""
            reply = market_reply(text, body.service, previous)
            history_answer = None
            if BRIEF_REQUEST.search(text):
                reply = ("Техническое задание можно обсудить с командой через форму связи. "
                         "В чате я могу ответить на вопросы об услугах и помочь уточнить задачу.")
            elif reply:
                history_answer = ("Показаны примеры открытых цен других студий. "
                                  "Стоимость проекта LYASKOVSKY оценивается отдельно.")
            reservation = start_action(state, request, session, body.action_id, tokens, local=reply is not None)
            started = True
            with session.active as scope:
                await send("start")
                parts = []
                size = 0
                guard = PriceGuard()
                async with asyncio.timeout(settings.ai_timeout_seconds):
                    if reply:
                        parts.append(reply)
                        await send("delta", text=reply)
                    elif settings.mock:
                        for part in re.findall(r"\S+\s*", mock_reply(text)):
                            await asyncio.sleep(.035)
                            parts.append(part)
                            await send("delta", text=part)
                    else:
                        async with aclosing(state.provider.stream(messages, usage)) as upstream:
                            async for part in upstream:
                                size += len(part)
                                if size > 20000:
                                    raise Problem(502, "output_length")
                                visible = guard.push(part)
                                if visible:
                                    parts.append(visible)
                                    await send("delta", text=visible)
                if not settings.mock and reply is None:
                    visible = guard.push("", final=True)
                    if visible:
                        parts.append(visible)
                        await send("delta", text=visible)
                answer = safe_text("".join(parts))
                if not answer:
                    raise Problem(502, "stream_interrupted")
                await send("suggestions", actions=["contact"])
                await send("done", complete=True)
                await completed.wait()
                session.history.append((text, history_answer or answer))
                del session.history[:max(0, len(session.history) - settings.ai_max_history_messages // 2)]
            if scope.cancelled_caught:
                await send("error", code="cancelled")
                await send("done", complete=False)
        except (Problem, TimeoutError) as error:
            code = public_code(error.code) if isinstance(error, Problem) else "timeout"
            await send("error", code=code)
            await send("done", complete=False)
        finally:
            if started:
                finish_action(state, session, reservation, usage)
            sender.close()

    async def stream():
        sender, receiver = create_memory_object_stream(1)
        completed = asyncio.Event()
        task = asyncio.create_task(generate(sender, completed))
        try:
            async for name, data in receiver:
                yield event(name, **data)
                if name == "done" and data.get("complete"):
                    completed.set()
            await task
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError), CancelScope(shield=True):
                await task
            receiver.close()

    return ChatResponse(stream(), media_type="text/event-stream", headers={
        "Cache-Control": "no-store", "X-Accel-Buffering": "no", "X-Content-Type-Options": "nosniff"
    })


@router.post("/estimate")
async def estimate_project(request: Request):
    state = check(request)
    token = session_token(request)
    brief = await parse_body(request, Brief)
    state.sessions.get(token)
    if not brief.bounded():
        raise Problem(422, "invalid_brief")
    if not state.estimate_limit.allow(source_ip(request, state.settings)):
        raise Problem(429, "rate_limit")
    return json_response(estimate(brief, state.pricing))
