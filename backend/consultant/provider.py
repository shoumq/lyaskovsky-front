import json
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

import httpx
from pydantic import ValidationError

from .http import Problem
from .models import Brief

def without_titles(value):
    if isinstance(value, dict):
        return {key: without_titles(item) for key, item in value.items() if key != "title"}
    if isinstance(value, list):
        return [without_titles(item) for item in value]
    return value


BRIEF_SCHEMA = without_titles(Brief.model_json_schema())


@dataclass
class Usage:
    pending: bool = False
    cost: Decimal | None = None

    def read(self, payload):
        usage = payload.get("usage")
        if self.pending or not isinstance(usage, dict):
            return
        try:
            cost = Decimal(str(usage.get("cost_rub")))
            if cost.is_finite() and 0 <= cost <= 1_000_000:
                self.cost = cost
        except InvalidOperation:
            pass


async def utf8_lines(response):
    buffer = bytearray()
    async for data in response.aiter_bytes():
        buffer.extend(data)
        while (separator := buffer.find(b"\n")) >= 0:
            if separator > 65536:
                raise Problem(502, "stream_error")
            line = bytes(buffer[:separator]).rstrip(b"\r").decode("utf-8")
            del buffer[:separator + 1]
            yield line
        if len(buffer) > 65536:
            raise Problem(502, "stream_error")
    if buffer:
        yield buffer.decode("utf-8").rstrip("\r")


class AITunnel:
    def __init__(self, client, settings):
        self.client = client
        self.settings = settings

    def parameters(self, messages, brief):
        settings = self.settings
        data = {
            "model": settings.aitunnel_brief_model if brief else settings.aitunnel_chat_model,
            "messages": messages,
            "stream": not brief,
            "temperature": 0.3,
            "max_tokens": settings.ai_brief_max_output_tokens if brief else settings.ai_max_output_tokens,
            "provider": {
                "data_collection": "deny", "zdr": True, "require_parameters": True,
                "only": settings.aitunnel_allowed_providers.split(","), "allow_fallbacks": False,
            },
        }
        if brief:
            data["response_format"] = {"type": "json_schema", "json_schema": {
                "name": "project_brief", "strict": True, "schema": BRIEF_SCHEMA,
            }}
        return data

    def request(self, messages, brief=False):
        headers = {
            "Authorization": "Bearer " + self.settings.aitunnel_api_key.get_secret_value(),
            "Content-Type": "application/json",
            "Accept": "application/json" if brief else "text/event-stream",
        }
        self.client.cookies.clear()
        return self.client.stream(
            "POST", self.settings.aitunnel_base_url + "/chat/completions",
            headers=headers, json=self.parameters(messages, brief), follow_redirects=False,
        )

    @staticmethod
    def check(response, usage):
        usage.pending = response.headers.get("X-AITunnel-Cost-Pending", "").lower() == "true"
        status = response.status_code
        if status == 200:
            return
        code = {401: "provider_auth", 403: "provider_auth", 402: "provider_payment",
                404: "provider_route", 429: "provider_rate"}.get(status)
        raise Problem(502, code or ("provider_unavailable" if status >= 500 else "provider_request"))

    async def stream(self, messages, usage):
        finish = None
        try:
            async with self.request(messages) as response:
                self.check(response, usage)
                async for line in utf8_lines(response):
                    if line == "event: error":
                        raise Problem(502, "stream_error")
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        if finish != "stop":
                            raise Problem(502, "output_length" if finish == "length" else "stream_error")
                        return
                    payload = json.loads(data, parse_float=Decimal)
                    usage.read(payload)
                    if payload.get("error"):
                        raise Problem(502, "stream_error")
                    choices = payload.get("choices", [])
                    if not choices:
                        continue
                    choice = choices[0]
                    finish = choice.get("finish_reason") or finish
                    delta = choice.get("delta") or {}
                    if delta.get("refusal") or finish in {"error", "content_filter", "tool_calls"}:
                        raise Problem(502, "stream_error")
                    content = delta.get("content")
                    if isinstance(content, str) and content:
                        yield content
                raise Problem(502, "stream_interrupted")
        except httpx.TimeoutException:
            raise Problem(504, "timeout") from None
        except (httpx.HTTPError, ValueError, TypeError, AttributeError, IndexError):
            raise Problem(502, "stream_interrupted") from None

    async def brief(self, messages, usage):
        try:
            async with self.request(messages, brief=True) as response:
                self.check(response, usage)
                body = bytearray()
                async for chunk in response.aiter_bytes():
                    body.extend(chunk)
                    if len(body) > 131072:
                        raise Problem(502, "invalid_brief")
                payload = json.loads(body, parse_float=Decimal)
                usage.read(payload)
                choice = payload["choices"][0]
                message = choice["message"]
                if payload.get("error") or choice.get("finish_reason") != "stop" or message.get("refusal"):
                    raise Problem(502, "invalid_brief")
                brief = Brief.model_validate_json(message["content"])
                if not brief.bounded():
                    raise Problem(502, "invalid_brief")
                return brief
        except httpx.TimeoutException:
            raise Problem(504, "timeout") from None
        except (httpx.HTTPError, ValidationError, ValueError, KeyError, TypeError, IndexError, AttributeError):
            raise Problem(502, "invalid_brief") from None
