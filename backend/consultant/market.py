import json
import re
from pathlib import Path

CATALOG = json.loads(
    (Path(__file__).with_name("knowledge") / "market-prices.json").read_text(encoding="utf-8")
)
PRICE_QUESTION = re.compile(
    r"\b(?:прайс\w*|поч[её]м|стоимост\w*|сколько\s+(?:будет\s+)?(?:стоит\w*|обойд[её]тся)|"
    r"цен[аыуеой]|како[йв]\s+бюджет)\b", re.I
)
SERVICE_TERMS = {
    "corporate-systems": r"корпоративн|внутренн|\bcrm\b",
    "web-portals": r"кабинет|портал|веб[- ]?сервис",
    "integrations": r"интеграц|синхронизац|автоматизац|обмен|\b1[сc]\b",
    "ai-assistants": r"\b(?:ai|ии|rag)\b|ассистент|помощник|баз[ауы]\s+знан",
}


def market_reply(text, service, previous=""):
    if not PRICE_QUESTION.search(text):
        return None

    def matching_services(question):
        return [slug for slug, pattern in SERVICE_TERMS.items() if re.search(pattern, question, re.I)]

    offers = CATALOG["offers"]
    selected = matching_services(text) or matching_services(previous)
    if not selected:
        selected = [service] if service in offers else list(offers)

    lines = ["**Рыночные ориентиры по открытым прайсам студий.** Стоимость проекта LYASKOVSKY оценивается отдельно."]
    for slug in selected:
        offer = offers[slug]
        lines.append(f"- {offer['studio']} — {offer['scope']}. {offer['price']}.")
    lines.append("Для оценки вашей задачи расскажите, какие функции и интеграции нужны в первой версии.")
    return "\n".join(lines)
