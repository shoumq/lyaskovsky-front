import json
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, model_validator

from .models import StrictModel

Complexity = Literal["low", "medium", "high"]
Rate = Annotated[Decimal, Field(gt=0, le=10_000_000, allow_inf_nan=False)]


class Pricing(StrictModel):
    currency: Literal["RUB"]
    hourly_rub: tuple[Rate, Rate] | None
    hours: dict[Complexity, tuple[Rate, Rate]]

    @model_validator(mode="after")
    def ordered_ranges(self):
        if any(low > high for low, high in [
            *self.hours.values(), *([self.hourly_rub] if self.hourly_rub else [])
        ]):
            raise ValueError("ranges must be ascending")
        return self


def load_pricing():
    try:
        return Pricing.model_validate_json(Path(__file__).with_name("pricing.json").read_bytes())
    except (OSError, ValueError):
        return Pricing(currency="RUB", hourly_rub=None, hours={})


def estimate(brief, pricing):
    reasons = []
    score = 0
    if brief.integrations:
        reasons.append("Нужно проверить доступность API и согласовать обмен данными.")
        score += min(3, len(brief.integrations) + 1)
    if len(brief.users) > 1:
        reasons.append("У разных групп пользователей могут быть разные права и сценарии.")
        score += 1
    if len(brief.mvp) > 4:
        reasons.append("В MVP несколько отдельных сценариев, которые нужно спроектировать и проверить.")
        score += 2
    if brief.risks or brief.questions:
        reasons.append("До оценки трудозатрат нужно уточнить риски или открытые вопросы.")
        score += 1
    if not reasons:
        reasons.append("В описании пока нет признаков сложного MVP. Границы задачи нужно подтвердить.")
    level = "high" if score >= 5 else "medium" if score >= 2 else "low"
    bounds = pricing.hours.get(level)
    price = None
    if pricing.hourly_rub and bounds:
        low, high = (rate * hours for rate, hours in zip(pricing.hourly_rub, bounds))
        price = {"min": int(low.to_integral_value(rounding=ROUND_FLOOR)),
                 "max": int(high.to_integral_value(rounding=ROUND_CEILING)), "currency": pricing.currency}
    return {"complexity": level, "reasons": reasons, "range": price, "preliminary": True}
