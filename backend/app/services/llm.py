from collections.abc import AsyncIterator

from groq import AsyncGroq

from app.config import LLM_MODEL


async def chat(client: AsyncGroq, system_prompt: str, messages: list) -> str:
    """Non-streaming call, kept for any internal use that needs a single
    complete string rather than incremental tokens (the three LLM-calling
    routes now use chat_stream() below instead)."""
    full_messages = [{"role": "system", "content": system_prompt}] + messages
    response = await client.chat.completions.create(
        model=LLM_MODEL,
        messages=full_messages,
    )
    return response.choices[0].message.content


async def chat_stream(client: AsyncGroq, system_prompt: str, messages: list) -> AsyncIterator[str]:
    """Yields response text incrementally via Groq's stream=True, instead of
    blocking until the full completion is ready."""
    full_messages = [{"role": "system", "content": system_prompt}] + messages
    stream = await client.chat.completions.create(
        model=LLM_MODEL,
        messages=full_messages,
        stream=True,
    )
    async for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta
