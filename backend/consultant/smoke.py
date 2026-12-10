"""Opt-in synthetic check of chat through a running HTTPS API."""
import argparse
import asyncio
import secrets
from urllib.parse import urlsplit

import httpx

PROMPT = "Мне нужна CRM для двух клиник с интеграцией с 1С. В MVP нужен общий реестр заявок и обмен статусами."


async def check(origin):
    async with httpx.AsyncClient(
        base_url=origin, headers={"Origin": origin}, timeout=130, follow_redirects=False, trust_env=False
    ) as client:
        health = (await client.get("/api/ai/health")).raise_for_status().json()
        if not (health["enabled"] and health["ready"]):
            raise RuntimeError("AI is disabled or not configured")
        session = (await client.post("/api/ai/session", json={"acknowledged": True})).raise_for_status().json()
        auth = {"Authorization": "Bearer " + session["token"]}
        try:
            async with client.stream("POST", "/api/ai/chat", headers=auth, json={
                "text": PROMPT, "service": "corporate-systems", "action_id": secrets.token_hex(16),
            }) as stream:
                stream.raise_for_status()
                complete = False
                async for line in stream.aiter_lines():
                    if line == 'data: {"complete": true}':
                        complete = True
                    if line == "event: error":
                        raise RuntimeError("Chat reported an error")
                if not complete:
                    raise RuntimeError("Chat ended incomplete")
            print("Chat completed. No contact submission was made.")
        finally:
            await client.delete("/api/ai/session", headers=auth)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("origin")
    parser.add_argument("--allow-paid", action="store_true", help="Allow a potentially billable call")
    options = parser.parse_args()
    if not options.allow_paid:
        parser.error("explicit --allow-paid is required")
    origin = options.origin.rstrip("/")
    url = urlsplit(origin)
    if not url.hostname or url.username or url.password or url.path or url.query or url.fragment:
        parser.error("provide a single origin")
    if url.scheme != "https" and not (url.scheme == "http" and url.hostname in {"localhost", "127.0.0.1", "::1"}):
        parser.error("use HTTPS or a local HTTP origin")
    try:
        asyncio.run(check(origin))
    except (httpx.HTTPError, RuntimeError, ValueError, KeyError) as error:
        parser.exit(1, f"Smoke check failed ({type(error).__name__}). Review server configuration.\n")


if __name__ == "__main__":
    main()
