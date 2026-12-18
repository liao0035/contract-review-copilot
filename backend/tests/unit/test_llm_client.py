from types import SimpleNamespace

import httpx
import openai
import pytest
from pydantic import BaseModel

from app.core.config import Settings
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


def _status_error(error_class, status, message="provider text", headers=None):
    request = httpx.Request("POST", "http://x/v1/chat/completions")
    response = httpx.Response(status, headers=headers or {}, request=request)
    return error_class(message, response=response, body=None)


@pytest.mark.parametrize(
    ("error", "code"),
    [
        # A spend-cap 429 carries no retry-after header.
        (_status_error(openai.RateLimitError, 429), "quota_exceeded"),
        (
            _status_error(
                openai.BadRequestError, 400, "Workspace spend limit reached"
            ),
            "quota_exceeded",
        ),
        (
            _status_error(
                openai.BadRequestError, 400, "Your credit balance is too low"
            ),
            "quota_exceeded",
        ),
        # A plain rate limit says when to come back.
        (
            _status_error(
                openai.RateLimitError,
                429,
                "Rate limit exceeded",
                headers={"retry-after": "5"},
            ),
            "service_busy",
        ),
        (_status_error(openai.InternalServerError, 500), "service_busy"),
        (
            openai.APITimeoutError(httpx.Request("POST", "http://x/")),
            "service_busy",
        ),
        (_status_error(openai.AuthenticationError, 401), "invalid_credentials"),
        (_status_error(openai.PermissionDeniedError, 403), "invalid_credentials"),
        (_status_error(openai.BadRequestError, 400, "Invalid schema"), "llm_failed"),
    ],
)
def test_provider_failures_are_classified(error, code, caplog):
    def parse(**_):
        raise error

    llm = OpenAICompatibleLLM(model="m", client=_client(parse))

    with pytest.raises(LLMError) as raised:
        llm.complete(system="s", user="u", schema=Answer)

    assert raised.value.code == code
    # Neither the reviewer's message nor the log may carry the provider's text.
    assert "provider text" not in str(raised.value)
    assert "provider text" not in caplog.text
    assert f"kind={code}" in caplog.text


def _settings(**values):
    # _env_file=None: ignore the developer's local backend/.env.
    return Settings(_env_file=None, **values)


@pytest.mark.parametrize(
    ("values", "missing"),
    [
        ({}, ["LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL"]),
        ({"llm_api_key": "k", "llm_model": "m"}, ["LLM_BASE_URL"]),
        ({"llm_api_key": "k", "llm_base_url": "http://x/"}, ["LLM_MODEL"]),
        ({"llm_base_url": "http://x/", "llm_model": "m"}, ["LLM_API_KEY"]),
    ],
)
def test_missing_settings_are_named_in_the_error(values, missing):
    with pytest.raises(LLMError) as error:
        OpenAICompatibleLLM.from_settings(_settings(**values))

    message = str(error.value)
    for name in missing:
        assert name in message
    # Names that are set must not be reported as missing.
    for name in {"LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL"} - set(missing):
        assert name not in message


def test_builds_client_when_all_settings_are_present():
    settings = _settings(llm_api_key="k", llm_base_url="http://x/", llm_model="m")

    llm = OpenAICompatibleLLM.from_settings(settings)

    assert llm._model == "m"
