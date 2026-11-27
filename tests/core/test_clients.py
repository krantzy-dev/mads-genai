import httpx2
import pytest

from mads_genai.core.clients import (
    PLACEHOLDER_API_KEY,
    check_server,
    get_client,
    list_models,
)
from mads_genai.core.errors import ServerUnavailableError
from mads_genai.core.servers import ServerConfig

SERVER = ServerConfig(kind="lmstudio", url="http://lm.test:1234/v1")


def models_response(*ids: str) -> httpx2.Response:
    return httpx2.Response(
        200,
        json={
            "object": "list",
            "data": [{"id": i, "object": "model", "owned_by": "me"} for i in ids],
        },
    )


def mock_client(handler) -> httpx2.Client:
    return httpx2.Client(transport=httpx2.MockTransport(handler))


def test_get_client_uses_url_and_placeholder_key():
    client = get_client(SERVER)

    assert str(client.base_url) == "http://lm.test:1234/v1/"
    assert client.api_key == PLACEHOLDER_API_KEY


def test_list_models_sorted_and_sends_token():
    seen = {}

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen["url"] = str(request.url)
        seen["auth"] = request.headers["authorization"]
        return models_response("qwen3-0.6b", "gemma3", "llama")

    models = list_models(SERVER, "secret", http_client=mock_client(handler))

    assert models == ["gemma3", "llama", "qwen3-0.6b"]
    assert seen["url"] == "http://lm.test:1234/v1/models"
    assert seen["auth"] == "Bearer secret"


@pytest.mark.parametrize(
    ("status", "message"),
    [(401, "Token fehlt"), (500, "Status 500")],
)
def test_list_models_http_errors(status, message):
    client = mock_client(lambda request: httpx2.Response(status, json={}))

    with pytest.raises(ServerUnavailableError, match=message):
        list_models(SERVER, http_client=client)


def test_list_models_connection_error():
    def handler(request):
        raise httpx2.ConnectError("refused", request=request)

    with pytest.raises(ServerUnavailableError, match="Keine Verbindung"):
        list_models(SERVER, http_client=mock_client(handler))


def test_list_models_timeout():
    def handler(request):
        raise httpx2.ReadTimeout("slow", request=request)

    with pytest.raises(ServerUnavailableError, match="Zeitüberschreitung"):
        list_models(SERVER, http_client=mock_client(handler))


def test_check_server_reachable():
    client = mock_client(lambda request: models_response("a", "b"))

    status = check_server(SERVER, http_client=client)

    assert status.reachable
    assert status.model_count == 2
    assert status.latency_ms is not None
    assert status.error is None


def test_check_server_unreachable_does_not_raise():
    def handler(request):
        raise httpx2.ConnectError("refused", request=request)

    status = check_server(SERVER, http_client=mock_client(handler))

    assert not status.reachable
    assert "Keine Verbindung" in status.error
    assert status.model_count is None
