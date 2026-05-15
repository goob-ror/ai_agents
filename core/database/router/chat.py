import os
import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from core.ai.personas import get_persona, get_region
from core.security.encryption import decrypt_api_key

router = APIRouter(prefix="/api/chat", tags=["chat"])

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
GEMINI_FALLBACK = "gemini-2.5-flash-lite"  # used if primary returns 503/429

RETRY_STATUSES = {429, 500, 502, 503, 504}
MAX_RETRIES = 3


# ── Shared helpers ────────────────────────────────────────────────────────────

def _get_key(env_var: str) -> str:
    from dotenv import load_dotenv
    load_dotenv(override=True)
    raw = os.getenv(env_var, "")
    if not raw:
        return ""
    try:
        return decrypt_api_key(raw)
    except Exception:
        return raw


def _get_provider() -> str:
    return os.getenv("AI_PROVIDER", "gemini").lower()


async def _with_retry(fn, label: str) -> str:
    """
    Call async fn() up to MAX_RETRIES times on transient HTTP errors.
    Waits 2^attempt seconds between retries (2s, 4s, 8s).
    Raises HTTPException on final failure.
    """
    import asyncio
    last_err = None
    for attempt in range(MAX_RETRIES):
        try:
            return await fn()
        except httpx.HTTPStatusError as e:
            last_err = e
            if e.response.status_code not in RETRY_STATUSES:
                # Non-retryable (e.g. 400 bad request, 401 auth) — fail immediately
                raise HTTPException(
                    status_code=502,
                    detail=f"{label} error {e.response.status_code}: {e.response.text[:200]}"
                )
            wait = 2 ** (attempt + 1)
            print(f"[chat] {label} {e.response.status_code} — retry {attempt + 1}/{MAX_RETRIES} in {wait}s", flush=True)
            await asyncio.sleep(wait)
        except httpx.TimeoutException:
            last_err = Exception("Request timed out")
            wait = 2 ** (attempt + 1)
            print(f"[chat] {label} timeout — retry {attempt + 1}/{MAX_RETRIES} in {wait}s", flush=True)
            await asyncio.sleep(wait)

    raise HTTPException(
        status_code=502,
        detail=f"{label} failed after {MAX_RETRIES} retries: {last_err}"
    )


async def _llm_call(prompt: str) -> str:
    """Route to the active AI provider with automatic retry on transient errors."""
    provider = _get_provider()

    if provider == "gemini":
        key = _get_key("GEMINI_API_KEY")
        if not key:
            raise HTTPException(status_code=400, detail="Gemini API key not configured. Go to Settings.")
        model = os.getenv("GEMINI_MODEL", GEMINI_MODEL)
        url = GEMINI_URL.format(model=model)

        async def _call():
            async with httpx.AsyncClient(timeout=60) as client:
                res = await client.post(
                    f"{url}?key={key}",
                    json={"contents": [{"parts": [{"text": prompt}]}]}
                )
                res.raise_for_status()
                return res.json()["candidates"][0]["content"]["parts"][0]["text"]

        return await _with_retry(_call, "Gemini")

    if provider == "claude":
        key = _get_key("CLAUDE_API_KEY")
        if not key:
            raise HTTPException(status_code=400, detail="Claude API key not configured. Go to Settings.")
        model = os.getenv("CLAUDE_MODEL", "claude-3-5-haiku-20241022")

        async def _call():
            async with httpx.AsyncClient(timeout=60) as client:
                res = await client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                             "content-type": "application/json"},
                    json={"model": model, "max_tokens": 2048,
                          "messages": [{"role": "user", "content": prompt}]}
                )
                res.raise_for_status()
                return res.json()["content"][0]["text"]

        return await _with_retry(_call, "Claude")

    if provider == "openai":
        key = _get_key("OPENAI_API_KEY")
        if not key:
            raise HTTPException(status_code=400, detail="OpenAI API key not configured. Go to Settings.")
        model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

        async def _call():
            async with httpx.AsyncClient(timeout=60) as client:
                res = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {key}"},
                    json={"model": model,
                          "messages": [{"role": "user", "content": prompt}]}
                )
                res.raise_for_status()
                return res.json()["choices"][0]["message"]["content"]

        return await _with_retry(_call, "OpenAI")

    raise HTTPException(status_code=400, detail=f"Unknown AI provider: {provider}")


# ── Request models ────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    agent_id: str
    message: str


class ScoutRequest(BaseModel):
    agent_id: str
    keyword: str


class FindVideosRequest(BaseModel):
    agent_id: str
    topics: List[str]          # topic labels chosen by the user


class CaptionRequest(BaseModel):
    agent_id: str
    clip_title: str
    hook_sentence: str
    virality_reason: str
    platforms: List[str] = ["tiktok", "instagram", "youtube"]


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("")
async def chat(req: ChatRequest):
    """General freeform chat with an agent persona."""
    prompt = f"{get_persona(req.agent_id)}\n\nUser: {req.message}\n\nAssistant:"
    try:
        reply = await _llm_call(prompt)
        return {"response": reply}
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=502, detail=f"AI API error: {e.response.text}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/scout")
async def scout(req: ScoutRequest):
    """
    Step 1 of the workflow.
    Agent scouts trending topics for a keyword and returns 5 options for the user to pick.
    """
    from core.trends.finder import scout_trends
    from core.trends.analyzer import analyze_trends

    region = get_region(req.agent_id)
    persona = get_persona(req.agent_id)

    try:
        trend_data = scout_trends(req.keyword, region=region)
        options = analyze_trends(persona, req.keyword, trend_data)
        if not options:
            raise HTTPException(status_code=502, detail="LLM returned no topic options. Try a different keyword.")
        return {
            "keyword": req.keyword,
            "region": region,
            "options": options,
            "raw_trending": trend_data.get("trending_queries", []),
        }
    except HTTPException:
        raise
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=502, detail=f"AI API error ({e.response.status_code}). Try again in a moment.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/find-videos")
async def find_videos(req: FindVideosRequest):
    """
    Step 2 of the workflow.
    Given chosen topic labels, find the best YouTube videos sorted by views.
    Returns top videos — frontend will show these for user confirmation before clipping.
    """
    from core.trends.finder import find_videos as _find_videos

    region = get_region(req.agent_id)
    try:
        videos = _find_videos(req.topics, max_per_topic=3, region=region)
        # Return empty list gracefully — frontend handles the empty state
        return {"videos": videos}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/caption")
async def write_caption(req: CaptionRequest):
    """
    Step 4 of the workflow (after clipping).
    Writes SEO + FYP-optimised captions for each platform.
    """
    platforms_str = ", ".join(req.platforms)
    prompt = (
        f"{get_persona('caption-writer')}\n\n"
        f"Write captions for this short-form video clip:\n"
        f"Title: {req.clip_title}\n"
        f"Opening hook: {req.hook_sentence}\n"
        f"Why it's viral: {req.virality_reason}\n\n"
        f"Write one caption for each of these platforms: {platforms_str}\n\n"
        f"For each platform:\n"
        f"- Start with a scroll-stopping first line (the hook)\n"
        f"- Keep it under 150 characters for TikTok/Instagram, 500 for YouTube\n"
        f"- Include 5-8 relevant hashtags at the end\n"
        f"- End with a call-to-action\n\n"
        f"Respond ONLY with JSON, no markdown:\n"
        f'{{"captions": {{"tiktok": "...", "instagram": "...", "youtube": "..."}}}}'
    )
    try:
        raw = await _llm_call(prompt)
        import json, re
        text = raw.strip()
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
        data = json.loads(text)
        return data
    except json.JSONDecodeError:
        # Return raw if JSON parse fails — frontend handles gracefully
        return {"captions": {"raw": raw}}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
