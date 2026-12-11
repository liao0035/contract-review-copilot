from types import SimpleNamespace

import openai
import pytest
from pydantic import BaseModel

from app.llm.client import LLMError, OpenAICompatibleLLM


class Answer(BaseModel):
    value: str


def _client(parse):
    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(parse=parse)))


def _reply(parsed):
    message = SimpleNamespace(parsed=parsed)
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def test_sends_schema_and_returns_parsed_object():
    seen = {}

    def parse(**kwargs):
        seen.update(kwargs)
        return _reply(Answer(value="ok"))

    llm = OpenAICompatibleLLM(model="m", client=_client(parse))

    assert llm.complete(system="s", user="u", schema=Answer) == Answer(value="ok")
    assert seen["model"] == "m"
    assert seen["response_format"] is Answer
    assert [m["role"] for m in seen["messages"]] == ["system", "user"]


def test_missing_parsed_output_is_an_error():
    llm = OpenAICompatibleLLM(model="m", client=_client(lambda **_: _reply(None)))

    with pytest.raises(LLMError):
        llm.complete(system="s", user="u", schema=Answer)


def test_provider_errors_are_wrapped_without_contract_text():
    def parse(**_):
        raise openai.OpenAIError("echo: SECRET CLAUSE")

    llm = OpenAICompatibleLLM(model="m", client=_client(parse))

    with pytest.raises(LLMError) as error:
        llm.complete(system="s", user="SECRET CLAUSE", schema=Answer)
    assert "SECRET" not in str(error.value)
