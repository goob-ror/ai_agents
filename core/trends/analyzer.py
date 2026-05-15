"""
Trend analyzer — uses the active LLM to synthesize raw trend data
into structured topic options the user can choose from.
"""

import json
import os
import re
from typing import Dict, List

import httpx
from core.security.encryption import decrypt_api_key


def _get_key(env_var: str) -> str:
    raw = os.getenv(env_var, "").strip()
    if not raw:
        return ""
    try:
        return decrypt_api_key(raw)
    except Exception:
        return raw


def get_llm_fn():
    """Return the active LLM callable based on AI_PROVIDER env."""
    provider = os.getenv("AI_PROVIDER", "gemini").lower()
    retry_statuses = {429, 500, 502, 503, 504}
    max_retries = 3

    def _with_retry(fn, label):
        import time
        last_err = None
        for attempt in range(max_retries):
            try:
                return fn()
            except httpx.HTTPStatusError as e:
                last_err = e
                if e.response.status_code not in retry_statuses:
                    raise RuntimeError(f"{label} error {e.response.status_code}: {e.response.text[:200]}")
                wait = 2 ** (attempt + 1)
                print(f"[analyzer] {label} {e.response.status_code} — retry {attempt + 1}/{max_retries} in {wait}s", flush=True)
                time.sleep(wait)
            except httpx.TimeoutException:
                last_err = Exception("timeout")
                wait = 2 ** (attempt + 1)
                print(f"[analyzer] {label} timeout — retry {attempt + 1}/{max_retries} in {wait}s", flush=True)
                time.sleep(wait)
        raise RuntimeError(f"{label} failed after {max_retries} retries: {last_err}")

    def _gemini(prompt: str) -> str:
        key = _get_key("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY not set.")
        model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

        def _call():
            resp = httpx.post(f"{url}?key={key}",
                              json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=60)
            resp.raise_for_status()
            return resp.json()["candidates"][0]["content"]["parts"][0]["text"]

        return _with_retry(_call, "Gemini")

    def _claude(prompt: str) -> str:
        key = _get_key("CLAUDE_API_KEY")
        if not key:
            raise RuntimeError("CLAUDE_API_KEY not set.")

        def _call():
            resp = httpx.post("https://api.anthropic.com/v1/messages",
                              headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                                       "content-type": "application/json"},
                              json={"model": os.getenv("CLAUDE_MODEL", "claude-3-5-haiku-20241022"),
                                    "max_tokens": 2048,
                                    "messages": [{"role": "user", "content": prompt}]}, timeout=60)
            resp.raise_for_status()
            return resp.json()["content"][0]["text"]

        return _with_retry(_call, "Claude")

    def _openai(prompt: str) -> str:
        key = _get_key("OPENAI_API_KEY")
        if not key:
            raise RuntimeError("OPENAI_API_KEY not set.")

        def _call():
            resp = httpx.post("https://api.openai.com/v1/chat/completions",
                              headers={"Authorization": f"Bearer {key}"},
                              json={"model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                                    "messages": [{"role": "user", "content": prompt}]}, timeout=60)
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]

        return _with_retry(_call, "OpenAI")

    return {"gemini": _gemini, "claude": _claude, "openai": _openai}.get(provider, _gemini)


def _parse_json(raw: str) -> list:
    text = raw.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    # Find the JSON array
    start = text.find("[")
    end = text.rfind("]")
    if start != -1 and end != -1:
        return json.loads(text[start:end + 1])
    return json.loads(text)


SCOUT_PROMPT = """You are {persona}.

A user asked about: "{keyword}"

Here is real trend data collected right now:

Trending search queries related to this topic:
{trending_queries}

Top YouTube videos (by views in the last 30 days):
{top_videos}

Your task: synthesize this into exactly 5 distinct content topic options the user can choose to create short-form videos about.
Each option should be specific, viral-worthy, and relevant to the agent's region/niche.

Respond ONLY with a JSON array, no markdown:
[
  {{
    "id": 1,
    "topic": "short topic label",
    "angle": "one sentence describing the content angle",
    "why_viral": "one sentence on why this will perform well",
    "source": "trending_search | youtube_video"
  }},
  ...
]"""


def analyze_trends(persona: str, keyword: str, trend_data: Dict) -> List[Dict]:
    """
    Takes raw trend data from finder.scout_trends() and returns
    5 structured topic options via LLM synthesis.
    """
    trending_queries = trend_data.get("trending_queries", [])
    top_videos = trend_data.get("top_videos", [])

    queries_text = "\n".join(f"- {q}" for q in trending_queries) if trending_queries else "- (none found)"
    videos_text = "\n".join(
        f"- \"{v['title']}\" by {v['channel']} — {v['views']:,} views"
        for v in top_videos
    ) if top_videos else "- (none found)"

    prompt = SCOUT_PROMPT.format(
        persona=persona,
        keyword=keyword,
        trending_queries=queries_text,
        top_videos=videos_text,
    )

    llm_fn = get_llm_fn()
    raw = llm_fn(prompt)
    try:
        return _parse_json(raw)
    except Exception as e:
        print(f"[analyzer] JSON parse error: {e}\nRaw: {raw[:300]}", flush=True)
        return []
