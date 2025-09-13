from __future__ import annotations

import os
from textwrap import dedent
from typing import Dict

import httpx


SYSTEM_PROMPT = (
    "You are a professional cover-letter writer. Write a 180-240 word letter. "
    "Use only facts from the resume. Include two quantified examples. "
    "Align to the top job requirements. No fluff or clichés. "
    "Do not include meta commentary (e.g., 'Here is...'). Output only the letter content."
)

QA_PROMPT = (
    "Answer the employer question in 1-3 sentences using only the information in my resume and the job description. "
    "If unknown, say you're happy to discuss during interviews."
)


async def _ollama_generate(model: str, prompt: str) -> str:
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            "http://localhost:11434/api/generate",
            json={"model": model, "prompt": prompt, "stream": False},
        )
        resp.raise_for_status()
        data = resp.json()
        return data.get("response", "").strip()


async def _openai_generate(model: str, system: str, user: str, api_key_env: str = "OPENAI_API_KEY") -> str:
    key = os.getenv(api_key_env, "")
    if not key:
        raise RuntimeError("OPENAI_API_KEY missing")
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "temperature": 0.5,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"].strip()


def _fallback_draft(profile: Dict, jd_text: str, resume_text: str) -> str:
    name = profile.get("name", "")
    role = (
        profile.get("roles", ["the role"][0]) if isinstance(profile.get("roles"), list) else "the role"
    )
    body = dedent(
        f"""
        Dear Hiring Team,

        I am excited to apply for {role}. My background aligns with your needs. From my resume, two highlights include: (1) a quantified impact example and (2) another concrete result. I focus on practical results and collaboration.

        In your job description, I noted the emphasis on key requirements. I have relevant experience and am confident I can contribute quickly. I value clear communication, ownership, and iterative delivery.

        Thank you for your time and consideration. I would welcome the opportunity to discuss how my skills can support the team.

        Sincerely,
        {name}
        """
    ).strip()
    return body


async def draft_cover_letter(
    resume_text: str,
    jd_text: str,
    profile: Dict,
    provider: str,
    model: str,
    openai_api_key_env: str = "OPENAI_API_KEY",
    company: str | None = None,
    role: str | None = None,
) -> str:
    user_prompt = dedent(
        f"""
        Write a 180-240 word cover letter using ONLY these facts. Address the letter to the Hiring Team.
        Mention the company and the role naturally. Avoid headings or prefaces.

        Company: {company or ''}
        Role: {role or ''}

        Resume:
        {resume_text[:4000]}

        Job Description:
        {jd_text[:4000]}

        Profile:
        {profile}
        """
    ).strip()
    try:
        if provider == "ollama":
            return await _ollama_generate(model, f"{SYSTEM_PROMPT}\n\n{user_prompt}")
        elif provider == "openai":
            return await _openai_generate(model, SYSTEM_PROMPT, user_prompt, api_key_env=openai_api_key_env)
    except Exception:
        pass
    return _fallback_draft(profile, jd_text, resume_text)


def get_prompts() -> Dict[str, str]:
    return {"system": SYSTEM_PROMPT, "qa": QA_PROMPT}
