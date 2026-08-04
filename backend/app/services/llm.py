from groq import AsyncGroq

from app.config import GROQ_API_KEY, LLM_MODEL

client = AsyncGroq(api_key=GROQ_API_KEY)


async def chat(system_prompt: str, messages: list) -> str:
    full_messages = [{"role": "system", "content": system_prompt}] + messages
    response = await client.chat.completions.create(
        model=LLM_MODEL,
        messages=full_messages,
    )
    return response.choices[0].message.content
