from __future__ import annotations

from typing import Dict
from textwrap import dedent

import httpx


QA_PROMPT = (
    "Answer the employer question in 1-3 sentences using only the information in my resume and the job description. "
    "If unknown, say you're happy to discuss during interviews."
)


async def _ollama_generate(model: str, prompt: str) -> str:
    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post(
            "http://localhost:11434/api/generate",
            json={"model": model, "prompt": prompt, "stream": False},
        )
        r.raise_for_status()
        return r.json().get("response", "").strip()


async def _openai_generate(model: str, system: str, user: str, api_key: str) -> str:
    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "temperature": 0.3,
            },
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"].strip()


async def answer_question(question: str, resume_text: str, jd_text: str, cfg: Dict) -> str:
    provider = (cfg.get("ai", {}) or {}).get("provider", "ollama")
    model = (cfg.get("ai", {}) or {}).get("model", "llama3")
    if provider == "ollama":
        user = dedent(
            f"{QA_PROMPT}\n\nQuestion: {question}\n\nResume:\n{resume_text[:2000]}\n\nJD:\n{jd_text[:2000]}"
        )
        try:
            return await _ollama_generate(model, user)
        except Exception:
            return "Happy to discuss during interviews."
    else:
        import os

        key = os.getenv((cfg.get("ai", {}) or {}).get("openai_api_key_env", "OPENAI_API_KEY"), "")
        if not key:
            return "Happy to discuss during interviews."
        user = dedent(
            f"{QA_PROMPT}\n\nQuestion: {question}\n\nResume:\n{resume_text[:2000]}\n\nJD:\n{jd_text[:2000]}"
        )
        try:
            return await _openai_generate(model, "", user, key)
        except Exception:
            return "Happy to discuss during interviews."

