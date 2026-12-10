import json
from collections import Counter
from math import log
import re
import unicodedata
from pathlib import Path

from .http import Problem

KNOWLEDGE = Path(__file__).with_name("knowledge")
SENSITIVE = re.compile(
    r"(?ix)"
    r"[\w.+%-]+@[\w.-]+\.[\w-]{2,}|(?<!\w)@[\w.]{3,}|"
    r"\b(?:sk[-_]|gh[pousr]_|github_pat_|xox[baprs]-|ghs_|AKIA|ASIA)[a-z0-9_-]{8,}|"
    r"\beyJ[a-z0-9_-]+\.[a-z0-9_-]+\.[a-z0-9_-]+|"
    r"\b(?:[a-f0-9]{32,}|[a-z0-9_-]{40,})\b|"
    r"-----BEGIN [^-]+-----|"
    r"(?:\bbearer|\btoken|api[_ -]?key|пароль|секрет|\bpassword|\bsecret|\bтокен)"
    r"(?:\s*[:=]\s*|\s+)(?:\S{6,})(?=\s|$)|"
    r"(?:инн|снилс|кпп|бик|огрн(?:ип)?|паспорт|(?:расч[её]тный|корреспондентский)\s+сч[её]т)\s*[:№]?\s*(?:\d[ -]*){5,}|"
    r"\b(?:ул(?:ица)?\.?|проспект|переулок)\s+[^\n,;]{2,45},?\s+(?:д(?:ом)?\.?\s*)\d+|"
    r"\b(?:меня\s+зовут|фио\s*[:=])\s+[а-яёa-z-]+\s+[а-яёa-z-]+"
)
NUMBER = re.compile(r"(?<!\w)(?:\+?\d[\s().-]*){10,}\d?(?!\w)")


MONEY = re.compile(
    r"(?ix)(?:[$€₽]\s*\d|\d[\d .,—–-]*\s*(?:тыс\.?|млн\.?)?\s*(?:[$€₽]|руб\w*|rub\b|usd\b|доллар\w*)|"
    r"(?:стоимость|тариф|цена|ставка)\s*(?:составляет|от|[:=—–-])?\s*\d)"
)


def clean_text(text):
    normalized = unicodedata.normalize("NFKC", text)
    return "".join(
        char for char in normalized
        if unicodedata.category(char) not in {"Cc", "Cf", "Cs"} or char in "\n\t"
    )


def safe_text(text):
    text = clean_text(text).strip()
    if SENSITIVE.search(text) or NUMBER.search(text):
        raise Problem(422, "sensitive_data")
    return text


class PriceGuard:
    def __init__(self):
        self.tail = ""

    def push(self, text, final=False):
        self.tail += clean_text(text)
        if MONEY.search(self.tail):
            raise Problem(502, "unverified_price")
        if final:
            output, self.tail = self.tail, ""
            return output
        # Keep enough context around a number to detect prices split across tokens.
        suffix = max(0, len(self.tail) - 48)
        uncertain = re.search(r"[\d$€₽]|стоим|тариф|цен|ставк", self.tail[suffix:], re.I)
        boundary = suffix + uncertain.start() if uncertain else max(0, len(self.tail) - 12)
        output, self.tail = self.tail[:boundary], self.tail[boundary:]
        return output


def token_bound(messages, schema=None):
    """UTF-8 byte upper estimate for text tokens, with framing and schema overhead."""
    size = 32 + sum(len(item["content"].encode("utf-8")) + 16 for item in messages)
    if schema:
        size += len(json.dumps(schema, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) + 64
    return size


# Common question words should not select a company fact by themselves.
STOP_WORDS = set("""
    без вам вами вас ваш ваша ваши весь где для если есть или как какая какие какой
    когда кому кто мне мой мы на не ни но нас наш них об он она они от по под после при про со так там то ты уже чем что это этот
    можно можете нужно расскажите сколько делаете работаете
""".split())


def search_terms(text):
    words = re.findall(r"[a-zа-я0-9]+", text.casefold().replace("ё", "е"))
    return {word[:5] for word in words if len(word) >= 2 and word not in STOP_WORDS}


class Context:
    def __init__(self):
        self.prompt = (KNOWLEDGE / "prompt.md").read_text(encoding="utf-8").strip()
        self.agency = (KNOWLEDGE / "agency.md").read_text(encoding="utf-8").strip()
        self.subcontract = (KNOWLEDGE / "subcontract.md").read_text(encoding="utf-8").strip()
        self.services = json.loads((KNOWLEDGE / "services.json").read_text(encoding="utf-8"))
        self.articles = {
            slug: " ".join([entry["name"], entry["description"], *(
                section["heading"] + ". " + section["text"] for section in entry["sections"]
            )])
            for slug, entry in self.services.items()
        }

        self.articles["subcontract"] = self.subcontract
        company = json.loads((KNOWLEDGE / "company.json").read_text(encoding="utf-8"))
        keywords = {
            slug: search_terms(entry["name"]) for slug, entry in self.services.items()
        }
        keywords["subcontract"] = search_terms("субподряд субподрядчик подрядчик backend API")
        for slug, entry in company.items():
            facts = entry["title"] + ". " + entry["answer"]
            self.articles[slug] = facts + " Источник: " + entry["source"]
            keywords[slug] = search_terms(entry["title"] + " " + " ".join(entry["questions"]))
        self.keywords = keywords
        self.terms = {slug: search_terms(facts.split(" Источник:")[0]) | keywords[slug]
                      for slug, facts in self.articles.items()}
        frequencies = Counter(term for terms in self.terms.values() for term in terms)
        self.weights = {term: log(1 + len(self.terms) / count) for term, count in frequencies.items()}

    def retrieve(self, text, service, previous=""):
        query = search_terms(text)
        if not query:
            query = search_terms(previous)
        scores = {
            slug: sum(self.weights[term] * (3 if term in self.keywords[slug] else 1)
                      for term in query & terms)
            for slug, terms in self.terms.items()
        }
        ranked = sorted(scores, key=lambda slug: (scores[slug], slug == service), reverse=True)
        selected = [slug for slug in ranked if scores[slug]][:2]
        if service in self.services and service not in selected:
            selected = selected[:1] + [service]
        return [self.articles[slug] for slug in selected]

    def build(self, history, text, service, limit, output, schema=None):
        safe_query = safe_text(text)
        if not safe_query:
            raise Problem(422, "empty_input")
        pairs = [(safe_text(user), safe_text(answer)) for user, answer in history]
        last = {"role": "user", "content": safe_query}
        fragments = self.retrieve(safe_query, service, pairs[-1][0] if pairs else "")
        while True:
            system = safe_text(self.prompt + "\n\nПодтверждённое с сайта:\n" + "\n".join([self.agency, *fragments]))
            messages = [{"role": "system", "content": system}]
            for user, answer in pairs:
                messages.extend([{"role": "user", "content": user}, {"role": "assistant", "content": answer}])
            messages.append(last)
            tokens = token_bound(messages, schema)
            if tokens + output <= limit:
                if schema and not pairs:
                    raise Problem(422, "brief_context")
                return messages, tokens
            if len(pairs) > (1 if schema else 0):
                pairs.pop(0)
            elif fragments:
                fragments.pop()
            elif schema and pairs and pairs[-1][1]:
                # Preserve the visitor's latest description when an earlier answer is verbose.
                user, answer = pairs[-1]
                available = len(answer.encode("utf-8")) - (tokens + output - limit)
                pairs[-1] = (user, answer.encode("utf-8")[:max(0, available)].decode("utf-8", "ignore"))
            else:
                raise Problem(422, "context_limit")
