"""
Trend finder — discovers trending topics and finds matching YouTube videos.

Two functions:
  scout_trends(agent_id, query)  → trending topic options via pytrends + LLM synthesis
  find_videos(topics, max_per_topic) → YouTube Data API v3 search, sorted by views
"""

import os
from typing import Dict, List, Optional
from dotenv import load_dotenv

load_dotenv()

YOUTUBE_SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"
YOUTUBE_VIDEOS_URL = "https://www.googleapis.com/youtube/v3/videos"


def _youtube_api_key() -> str:
    """Read key at call time so it picks up .env changes without restart."""
    from dotenv import load_dotenv
    load_dotenv(override=True)
    return os.getenv("YOUTUBE_API_KEY", "")


# ── Trend scouting via pytrends + LLM ────────────────────────────────────────

def _get_pytrends_topics(keyword: str, region: str = "US") -> List[str]:
    """Use pytrends to get related rising queries for a keyword."""
    try:
        from pytrends.request import TrendReq  # type: ignore
        pt = TrendReq(hl="en-US", tz=360, timeout=(10, 30))
        pt.build_payload([keyword], cat=0, timeframe="now 7-d", geo=region)
        related = pt.related_queries()
        rising = related.get(keyword, {}).get("rising")
        if rising is not None and not rising.empty:
            return rising["query"].head(10).tolist()
        top = related.get(keyword, {}).get("top")
        if top is not None and not top.empty:
            return top["query"].head(10).tolist()
    except Exception as e:
        print(f"[finder] pytrends error: {e}", flush=True)
    return []


def _get_youtube_trending_topics(keyword: str, region: str = "US") -> List[Dict]:
    """
    Search YouTube for trending videos matching keyword.
    Filters out music videos and content with no speech (shorts, music, etc).
    """
    api_key = _youtube_api_key()
    if not api_key:
        print("[finder] YOUTUBE_API_KEY not set", flush=True)
        return []
    import httpx
    try:
        search_resp = httpx.get(
            YOUTUBE_SEARCH_URL,
            params={
                "part": "snippet",
                "q": keyword,
                "type": "video",
                "order": "viewCount",
                "publishedAfter": _days_ago_iso(90),   # wider window = more results
                "regionCode": region,
                "maxResults": 20,                       # fetch more so we can filter
                "videoDuration": "medium",              # 4–20 min — ensures real speech content
                "videoEmbeddable": "true",
                "key": api_key,
            },
            timeout=15,
        )
        search_resp.raise_for_status()
        items = search_resp.json().get("items", [])
        if not items:
            return []

        video_ids = [i["id"]["videoId"] for i in items if i.get("id", {}).get("videoId")]
        stats_resp = httpx.get(
            YOUTUBE_VIDEOS_URL,
            params={
                "part": "statistics,snippet,contentDetails",
                "id": ",".join(video_ids),
                "key": api_key,
            },
            timeout=15,
        )
        stats_resp.raise_for_status()
        stats_items = stats_resp.json().get("items", [])

        # Category IDs to exclude: 10=Music, 24=Entertainment (too broad but catches pure music)
        EXCLUDE_CATEGORIES = {"10"}
        # Keywords in title that signal music-only content
        MUSIC_TITLE_SIGNALS = {"#shorts", "official mv", "official video", "music video",
                               "lyric video", "lyrics", "audio only", "full album", "ost"}

        results = []
        for item in stats_items:
            stats = item.get("statistics", {})
            snippet = item.get("snippet", {})
            category_id = snippet.get("categoryId", "")
            title_lower = snippet.get("title", "").lower()
            views = int(stats.get("viewCount", 0))

            # Skip music category
            if category_id in EXCLUDE_CATEGORIES:
                continue
            # Skip if title contains music-only signals
            if any(sig in title_lower for sig in MUSIC_TITLE_SIGNALS):
                continue
            # Skip very low view count (< 10k) — not worth clipping
            if views < 10_000:
                continue

            results.append({
                "video_id": item["id"],
                "title": snippet.get("title", ""),
                "channel": snippet.get("channelTitle", ""),
                "views": views,
                "published_at": snippet.get("publishedAt", ""),
                "url": f"https://www.youtube.com/watch?v={item['id']}",
            })

        return sorted(results, key=lambda x: x["views"], reverse=True)
    except Exception as e:
        print(f"[finder] YouTube API error: {e}", flush=True)
        return []


def _days_ago_iso(days: int) -> str:
    from datetime import datetime, timedelta, timezone
    dt = datetime.now(timezone.utc) - timedelta(days=days)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def scout_trends(keyword: str, region: str = "US") -> Dict:
    """
    Discover trending topics related to a keyword.
    Returns pytrends rising queries + top YouTube videos as context.
    """
    trending_queries = _get_pytrends_topics(keyword, region)
    top_videos = _get_youtube_trending_topics(keyword, region)

    return {
        "keyword": keyword,
        "region": region,
        "trending_queries": trending_queries,       # list of strings
        "top_videos": top_videos[:5],               # top 5 for context
    }


def find_videos(topics: List[str], max_per_topic: int = 3, region: str = "US") -> List[Dict]:
    """
    For each chosen topic, find the best YouTube videos sorted by views.
    Returns a flat list of video dicts, deduplicated by video_id.
    Falls back to broader search if a specific topic returns nothing.
    """
    seen_ids = set()
    results = []
    for topic in topics:
        videos = _get_youtube_trending_topics(topic, region)
        # If specific topic returns nothing, try first two words as a broader query
        if not videos and len(topic.split()) > 2:
            broader = " ".join(topic.split()[:2])
            videos = _get_youtube_trending_topics(broader, region)
        for v in videos[:max_per_topic]:
            if v["video_id"] not in seen_ids:
                seen_ids.add(v["video_id"])
                v["topic"] = topic
                results.append(v)
    return sorted(results, key=lambda x: x["views"], reverse=True)
