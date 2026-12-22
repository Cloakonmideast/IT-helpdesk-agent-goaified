"""Minimal Gemini client for the guardrail classifier and embeddings. ADK makes the agent's own calls."""
import asyncio
import json
import time
import urllib.error
import urllib.request

from .config import env

API = "https://generativelanguage.googleapis.com/v1beta/openai"

def _post(path: str, body: dict) -> dict:
    request = urllib.request.Request(
        API + path, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {env('LLM_API_KEY')}"},
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code not in (429, 500, 502, 503) or attempt == 3:
                detail = error.read().decode(errors="replace")[:500]
                raise RuntimeError(f"LLM API returned {error.code}: {detail}") from error
            time.sleep(5 * (attempt + 1))  # free-tier rate limits

async def chat(messages: list[dict]) -> dict:
    body = {"model": env("LLM_MODEL", "gemini-3.1-flash-lite"), "messages": messages}
    data = await asyncio.to_thread(_post, "/chat/completions", body)
    return data["choices"][0]["message"]

async def embed(texts: list[str]) -> list[list[float]]:
    body = {"model": env("EMBED_MODEL", "gemini-embedding-001"), "input": texts, "dimensions": 768}
    data = await asyncio.to_thread(_post, "/embeddings", body)
    return [item["embedding"] for item in data["data"]]
