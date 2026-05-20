import os
import json
import logging
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

load_dotenv()

ARK_API_KEY = os.getenv("ARK_API_KEY")
ARK_BASE_URL = os.getenv("ARK_BASE_URL")
ARK_MODEL = os.getenv("ARK_MODEL")

logger = logging.getLogger(__name__)


def get_llm(temperature: float = 0.3, max_tokens: int = 4096) -> ChatOpenAI:
    return ChatOpenAI(
        api_key=ARK_API_KEY,
        base_url=ARK_BASE_URL,
        model=ARK_MODEL,
        temperature=temperature,
        max_tokens=max_tokens,
    )


async def call_llm(system_prompt: str, user_prompt: str, temperature: float = 0.3, max_tokens: int = 4096) -> str:
    llm = get_llm(temperature=temperature, max_tokens=max_tokens)
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    try:
        response = await llm.ainvoke(messages)
        return response.content
    except Exception as e:
        logger.error(f"LLM call failed: {e}")
        raise


async def call_llm_json(system_prompt: str, user_prompt: str, temperature: float = 0.1, max_tokens: int = 2048) -> dict:
    raw = await call_llm(system_prompt, user_prompt, temperature, max_tokens)
    try:
        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start != -1 and end > start:
            return json.loads(raw[start:end])
    except json.JSONDecodeError:
        pass
    try:
        start = raw.find("[")
        end = raw.rfind("]") + 1
        if start != -1 and end > start:
            return json.loads(raw[start:end])
    except json.JSONDecodeError:
        pass
    logger.warning(f"Failed to parse LLM JSON output: {raw[:200]}")
    return {"raw": raw}
