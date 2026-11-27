from typing import Any

from openai import OpenAI


def complete(
    prompt: str,
    client: OpenAI,
    *,
    model: str = "qwen2.5-coder-1.5b",
    user: str | None = None,
    **kwargs: Any,
) -> str:
    """Complete a prompt with OpenAI.

    Args:
        prompt (str): The Prompt you want completed
        client (OpenAI): Client to pass in
        model (str, optional): Optionally pass a specific model.
            Defaults to "qwen2.5-coder-1.5b".
        user (str | None, optional): Used as the message role.
            Defaults to None.
        **kwargs (Any): Any other arguments are passed through to
            chat.completions.create()

    Returns:
        str: Answer of the model
    """
    response = client.chat.completions.create(
        model=model,
        messages={
            "role": user or "",
            "content": prompt,
        },
        **kwargs,
    )
    return response.choices[0].message.content
