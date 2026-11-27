"""OpenAI-compatible clients for registered servers."""

import time

import httpx2
import openai
from openai import OpenAI
from pydantic import BaseModel

from mads_genai.core.errors import ServerUnavailableError
from mads_genai.core.servers import ServerConfig

PLACEHOLDER_API_KEY = "not-needed"


class ServerStatus(BaseModel):
    """Result of a server availability check.

    Attributes:
        reachable: Whether the server answered the model listing.
        latency_ms: Round-trip time of the request, if reachable.
        model_count: Number of models offered, if reachable.
        error: Human-readable error message, if not reachable.
    """

    reachable: bool
    latency_ms: float | None = None
    model_count: int | None = None
    error: str | None = None


def get_client(
    server: ServerConfig,
    token: str | None = None,
    *,
    timeout: float | None = None,
    max_retries: int = 2,
    http_client: httpx2.Client | None = None,
) -> OpenAI:
    """Create an OpenAI client for a server.

    Args:
        server: Server to connect to.
        token: API token. Without one a placeholder is sent, because some
            servers reject an empty ``Bearer`` header.
        timeout: Request timeout in seconds, ``None`` for the client default.
        max_retries: How often failed requests are retried.
        http_client: Custom HTTP client, e.g. with a mock transport in tests.

    Returns:
        A configured OpenAI client.
    """
    kwargs: dict = {}
    if timeout is not None:
        kwargs["timeout"] = timeout
    return OpenAI(
        base_url=str(server.url),
        api_key=token or PLACEHOLDER_API_KEY,
        max_retries=max_retries,
        http_client=http_client,
        **kwargs,
    )


def list_models(
    server: ServerConfig,
    token: str | None = None,
    *,
    timeout: float = 5.0,
    http_client: httpx2.Client | None = None,
) -> list[str]:
    """List the models a server offers.

    Requests are not retried, so an unreachable server fails fast.

    Args:
        server: Server to query.
        token: API token, if the server needs one.
        timeout: Request timeout in seconds.
        http_client: Custom HTTP client, e.g. with a mock transport in tests.

    Returns:
        Sorted model IDs.

    Raises:
        ServerUnavailableError: If the server is unreachable or rejects the
            request.
    """
    client = get_client(
        server, token, timeout=timeout, max_retries=0, http_client=http_client
    )
    try:
        models = client.models.list()
    except openai.AuthenticationError:
        raise ServerUnavailableError("Token fehlt oder ist ungültig (401).") from None
    except openai.APITimeoutError:
        raise ServerUnavailableError(
            f"Zeitüberschreitung nach {timeout:g}s bei {server.url}."
        ) from None
    except openai.APIConnectionError:
        raise ServerUnavailableError(f"Keine Verbindung zu {server.url}.") from None
    except openai.APIStatusError as e:
        raise ServerUnavailableError(
            f"Server antwortet mit Status {e.status_code}."
        ) from None
    return sorted(model.id for model in models)


def check_server(
    server: ServerConfig,
    token: str | None = None,
    *,
    timeout: float = 3.0,
    http_client: httpx2.Client | None = None,
) -> ServerStatus:
    """Check whether a server is reachable.

    Never raises for connection problems, so many servers can be checked in a
    row without one failure aborting the rest.

    Args:
        server: Server to check.
        token: API token, if the server needs one.
        timeout: Request timeout in seconds.
        http_client: Custom HTTP client, e.g. with a mock transport in tests.

    Returns:
        The status of the server.
    """
    start = time.perf_counter()
    try:
        models = list_models(server, token, timeout=timeout, http_client=http_client)
    except ServerUnavailableError as e:
        return ServerStatus(reachable=False, error=str(e))
    latency_ms = (time.perf_counter() - start) * 1000
    return ServerStatus(reachable=True, latency_ms=latency_ms, model_count=len(models))
