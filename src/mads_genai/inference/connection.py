from functools import cache

from openai import OpenAI


@cache
def get_client(server_url: str, api_key: str | None = None) -> OpenAI:
    """Get an OpenApi client with the given server URL and API key.

    Args:
        server_url (str): url of the server in the relevant notation
        api_key (str | None, optional): Api key. Defaults to None.

    Returns:
        OpenAI: OpenAI client
    """
    client = OpenAI(
        base_url=server_url,
        api_key=api_key or "",
    )
    return client
