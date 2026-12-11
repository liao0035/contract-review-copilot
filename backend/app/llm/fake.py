"""Canned LLM for tests: no network, no cost, records every prompt."""

from dataclasses import dataclass

from pydantic import BaseModel


@dataclass(frozen=True)
class Call:
    system: str
    user: str
    schema: type[BaseModel]


class FakeLLM:
    def __init__(self, responses: dict[type[BaseModel], BaseModel]):
        self._responses = responses
        self.calls: list[Call] = []

    def complete(self, *, system, user, schema):
        self.calls.append(Call(system, user, schema))
        return self._responses[schema]
