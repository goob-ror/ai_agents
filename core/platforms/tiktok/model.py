"""
TikTok uploader — uses Playwright with stored session cookies.
Session data is stored encrypted in social_accounts.sessions_data (DB)
or falls back to TIKTOK_SESSION env var.
"""

import json
import os
from typing import Optional
from dotenv import load_dotenv

load_dotenv()


def _get_session_cookies() -> Optional[list]:
    """Load TikTok session cookies from env (JSON list of cookie dicts)."""
    raw = os.getenv("TIKTOK_SESSION", "")
    if not raw:
        return None
    try:
        from core.security.encryption import decrypt_api_key
        decrypted = decrypt_api_key(raw)
        return json.loads(decrypted)
    except Exception:
        try:
            return json.loads(raw)
        except Exception:
            return None


async def upload(video_path: str, caption: str, schedule_time: Optional[str] = None) -> dict:
    """
    Upload a video to TikTok using Playwright automation.

    Args:
        video_path:    Local path to the mp4 file.
        caption:       Caption text including hashtags.
        schedule_time: ISO datetime string for scheduled post, or None for immediate.

    Returns dict with status and any response info.
    """
    cookies = _get_session_cookies()
    if not cookies:
        return {"status": "failed", "error": "TIKTOK_SESSION not configured. Add session cookies in Settings."}

    try:
        from playwright.async_api import async_playwright  # type: ignore
    except ImportError:
        return {"status": "failed", "error": "playwright not installed. Run: pip install playwright"}

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        await context.add_cookies(cookies)
        page = await context.new_page()

        try:
            # Navigate to TikTok upload page
            await page.goto("https://www.tiktok.com/upload", wait_until="networkidle", timeout=30000)

            # Upload the video file
            file_input = await page.wait_for_selector('input[type="file"]', timeout=15000)
            await file_input.set_input_files(video_path)

            # Wait for upload to process
            await page.wait_for_selector('[data-e2e="caption-input"]', timeout=60000)

            # Fill caption
            caption_input = await page.query_selector('[data-e2e="caption-input"]')
            await caption_input.click()
            await caption_input.fill(caption[:2200])  # TikTok caption limit

            # Post
            post_btn = await page.wait_for_selector('[data-e2e="post-button"]', timeout=10000)
            await post_btn.click()

            # Wait for success indicator
            await page.wait_for_selector('[data-e2e="upload-success"]', timeout=30000)
            return {"status": "posted", "platform": "tiktok"}

        except Exception as e:
            return {"status": "failed", "platform": "tiktok", "error": str(e)}
        finally:
            await browser.close()
