from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Service = Literal["corporate-systems", "web-portals", "integrations", "ai-assistants"]
ActionId = Annotated[str, Field(pattern=r"^[a-f0-9]{32}$")]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class NewSession(StrictModel):
    # Accept the field sent by older clients. Session creation requires no acknowledgment.
    acknowledged: Literal[True] | None = None


class Action(StrictModel):
    action_id: ActionId
    service: Service | None = None


class Chat(Action):
    text: str


class Brief(StrictModel):
    description: str
    goal: str | None
    users: list[str]
    mvp: list[str]
    stack: list[str]
    integrations: list[str]
    stages: list[str]
    risks: list[str]
    questions: list[str]

    def bounded(self):
        for value in self.model_dump().values():
            if isinstance(value, list):
                if len(value) > 16 or any(len(item) > 500 for item in value):
                    return False
            elif value is not None and len(value) > 2000:
                return False
        return bool(self.description.strip())
