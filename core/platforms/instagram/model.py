"""
Instagram uploader — uses Playwright with stored session cookies.
Session data is stored encrypted in social_accounts.sessions_data (DB)
or falls back to INSTAGRAM_SESSION env var.
"""

import json
import os
from typing import Optional
from dotenv import load_dotenv

load_dotenv()


def _get_session_cookies() -> Optional[list]:
    """Load Instagram session cookies from env (JSON list of cookie dicts)."""
    raw = os.getenv("INSTAGRAM_SESSION", "")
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
    Upload a Reel to Instagram using Playwright automation.

    Args:
        video_path:    Local path to the mp4 file.
        caption:       Caption text including hashtags.
        schedule_time: ISO datetime string for scheduled post, or None for immediate.

    Returns dict with status and any response info.
    """
    cookies = _get_session_cookies()
    if not cookies:
        return {"status": "failed", "error": "INSTAGRAM_SESSION not configured. Add session cookies in Settings."}

    try:
        from playwright.async_api import async_playwright  # type: ignore
    except ImportError:
        return {"status": "failed", "error": "playwright not installed. Run: pip install playwright"}

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 390, "height": 844},  # mobile viewport for Reels
            user_agent=(
                "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) "
                "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1"
            ),
        )
        await context.add_cookies(cookies)
        page = await context.new_page()

        try:
            await page.goto("https://www.instagram.com/", wait_until="networkidle", timeout=30000)

            # Click the create/+ button
            create_btn = await page.wait_for_selector('[aria-label="New post"]', timeout=15000)
            await create_btn.click()

            # Select Reel option
            reel_option = await page.wait_for_selector('text=Reel', timeout=10000)
            await reel_option.click()

            # Upload file
            file_input = await page.wait_for_selector('input[type="file"]', timeout=15000)
            await file_input.set_input_files(video_path)

            # Wait for video to process and advance to caption step
            await page.wait_for_selector('textarea[aria-label="Write a caption..."]', timeout=60000)

            # Fill caption
            caption_box = await page.query_selector('textarea[aria-label="Write a caption..."]')
            await caption_box.fill(caption[:2200])

            # Share
            share_btn = await page.wait_for_selector('text=Share', timeout=10000)
            await share_btn.click()

            await page.wait_for_timeout(5000)  # wait for post to submit
            return {"status": "posted", "platform": "instagram"}

        except Exception as e:
            return {"status": "failed", "platform": "instagram", "error": str(e)}
        finally:
            await browser.close()
