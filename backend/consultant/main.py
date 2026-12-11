import asyncio
import logging
from cabinet import actions, tracker
from cabinet.middleware import CabinetBoundary
import sqlite3
from contextlib import asynccontextmanager, suppress

import httpx
from fastapi import FastAPI, Request

from .ai import public_code, router
from .budget import Budget
from .config import load_settings
from .contact import deliver, health, submit
from .context import Context
from .estimate import load_pricing
from .http import Problem, RateLimit, json_response
from .provider import AITunnel
from .sessions import Sessions


async def prune_sessions(sessions, ttl):
    while True:
        await asyncio.sleep(min(ttl, 30))
        sessions.prune()


def create_app(settings=None, transport=None, mailer=deliver):
    @asynccontextmanager
    async def lifespan(app):
        config = settings or load_settings()
        state = app.state
        state.settings = config
        state.contact_limit = RateLimit(5, 15 * 60)
        state.session_limit = RateLimit(config.ai_rate_limit_per_minute, 60)
        state.generation_limit = RateLimit(config.ai_rate_limit_per_minute, 60)
        state.estimate_limit = RateLimit(config.ai_rate_limit_per_minute, 60)
        state.deliver = mailer
        state.sessions = Sessions(config.ai_max_sessions, config.ai_session_ttl_seconds,
                                  config.ai_max_concurrent_generations)
        state.ai_ready = config.ai_configured
        state.budget = None
        if config.ai_enabled and state.ai_ready:
            try:
                state.context = Context()
                state.pricing = load_pricing()
                if not config.mock:
                    state.budget = Budget(config.ai_cost_db, config.ai_daily_budget_rub)
            except (OSError, sqlite3.Error, ValueError, KeyError, TypeError):
                logging.getLogger("consultant").warning("AI configuration unavailable")
                state.ai_ready = False
        # The adapter gets this pool only. It has no visitor headers, cookies or proxy settings.
        async with httpx.AsyncClient(
            transport=transport, follow_redirects=False, verify=True, trust_env=False,
            timeout=httpx.Timeout(config.ai_timeout_seconds, connect=8),
            limits=httpx.Limits(max_connections=config.ai_max_concurrent_generations,
                                max_keepalive_connections=config.ai_max_concurrent_generations),
        ) as client:
            state.provider = AITunnel(client, config)
            worker = asyncio.create_task(prune_sessions(state.sessions, config.ai_session_ttl_seconds))
            tracker_headers = tracker.tracker_headers()
            tracker_worker = asyncio.create_task(tracker.tracker_loop(tracker_headers)) if tracker_headers else None
            try:
                yield
            finally:
                if tracker_worker:
                    tracker_worker.cancel()
                    with suppress(asyncio.CancelledError):
                        await tracker_worker
                worker.cancel()
                with suppress(asyncio.CancelledError):
                    await worker

    app = FastAPI(
        lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None, redirect_slashes=False,
        telemetry={"tracing": False, "metrics": False, "logs": False, "auto_configure": False},
    )

    @app.exception_handler(Problem)
    async def handle_problem(request: Request, error: Problem):
        code = public_code(error.code) if request.url.path.startswith("/api/ai/") else error.code
        return json_response({"error": code}, error.status)

    app.add_api_route("/api/health", health, methods=["GET"])
    app.add_api_route("/api/contact", submit, methods=["POST"])
    app.include_router(router)
    app.include_router(actions.router)
    app.add_middleware(CabinetBoundary)
    return app


app = create_app()
