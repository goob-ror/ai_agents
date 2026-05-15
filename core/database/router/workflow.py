"""
Workflow queue router — manages the clip → caption → scheduled upload pipeline.
Stores queue items in the videos DB table and dispatches uploads via cron.
"""

import os
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/api/workflow", tags=["workflow"])


class QueueItem(BaseModel):
    clip_path: str
    clip_title: str
    captions: dict                          # {tiktok: "...", instagram: "...", youtube: "..."}
    platforms: List[str]                    # ["tiktok", "instagram", "youtube"]
    schedule_time: Optional[str] = None     # ISO datetime, None = post immediately
    user_id: int = 1


class UploadNowRequest(BaseModel):
    queue_id: int


# ── DB helpers ────────────────────────────────────────────────────────────────

def _db():
    from core.database.server import Database
    db = Database()
    db.connect()
    return db


def _save_to_db(item: QueueItem) -> Optional[int]:
    """Insert into videos table, return the new video id."""
    import json
    try:
        db = _db()
        cursor = db.execute(
            """INSERT INTO videos (user_id, file_path, title, description, status)
               VALUES (%s, %s, %s, %s, 'downloaded')""",
            (item.user_id, item.clip_path, item.clip_title,
             json.dumps({"captions": item.captions, "platforms": item.platforms,
                         "schedule_time": item.schedule_time}))
        )
        if cursor:
            return cursor.lastrowid
        return None
    except Exception as e:
        print(f"[workflow] DB save failed: {e}", flush=True)
        return None
    finally:
        try:
            db.close()
        except Exception:
            pass


def _update_status(video_id: int, status: str):
    try:
        db = _db()
        db.execute("UPDATE videos SET status=%s WHERE id=%s", (status, video_id))
    except Exception as e:
        print(f"[workflow] DB status update failed: {e}", flush=True)
    finally:
        try:
            db.close()
        except Exception:
            pass


# ── Upload dispatcher ─────────────────────────────────────────────────────────

async def _dispatch_upload(video_id: int, clip_path: str, captions: dict, platforms: List[str]):
    """Run uploads to all requested platforms."""
    results = []

    if "tiktok" in platforms:
        from core.platforms.tiktok.model import upload as tiktok_upload
        caption = captions.get("tiktok", captions.get("raw", ""))
        result = await tiktok_upload(clip_path, caption)
        results.append(result)

    if "instagram" in platforms:
        from core.platforms.instagram.model import upload as ig_upload
        caption = captions.get("instagram", captions.get("raw", ""))
        result = await ig_upload(clip_path, caption)
        results.append(result)

    if "youtube" in platforms:
        # YouTube upload via OAuth — placeholder until OAuth flow is wired
        results.append({"status": "pending", "platform": "youtube",
                        "note": "YouTube OAuth upload not yet configured."})

    all_ok = all(r.get("status") == "posted" for r in results)
    _update_status(video_id, "uploaded" if all_ok else "failed")
    return results


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/queue")
async def queue_clip(item: QueueItem, background_tasks: BackgroundTasks):
    """
    Step 5 of the workflow.
    Queue a processed clip with its captions for upload.
    If schedule_time is None, uploads immediately in the background.
    """
    video_id = _save_to_db(item)
    if video_id is None:
        # DB not connected — still proceed with in-memory upload
        video_id = -1

    if item.schedule_time is None:
        # Upload now in background
        background_tasks.add_task(
            _dispatch_upload, video_id, item.clip_path, item.captions, item.platforms
        )
        return {"status": "uploading", "video_id": video_id,
                "message": "Upload started in background."}

    return {
        "status": "scheduled",
        "video_id": video_id,
        "schedule_time": item.schedule_time,
        "message": "Clip queued. Cron job will trigger upload at the scheduled time.",
    }


@router.get("/queue")
def list_queue():
    """List all queued/uploaded videos from DB."""
    try:
        db = _db()
        cursor = db.get_cursor()
        cursor.execute(
            "SELECT id, title, file_path, status, description, created_at "
            "FROM videos ORDER BY created_at DESC LIMIT 50"
        )
        rows = cursor.fetchall()
        db.close()
        return {"items": rows}
    except Exception as e:
        return {"items": [], "error": str(e)}


@router.post("/upload-now")
async def upload_now(req: UploadNowRequest):
    """Manually trigger upload for a queued video (used by cron job runner)."""
    import json
    try:
        db = _db()
        cursor = db.get_cursor()
        cursor.execute("SELECT * FROM videos WHERE id=%s", (req.queue_id,))
        row = cursor.fetchone()
        db.close()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"DB error: {e}")

    if not row:
        raise HTTPException(status_code=404, detail="Video not found in queue.")

    try:
        meta = json.loads(row.get("description") or "{}")
    except Exception:
        meta = {}

    captions = meta.get("captions", {})
    platforms = meta.get("platforms", ["tiktok", "instagram"])
    clip_path = row["file_path"]

    results = await _dispatch_upload(req.queue_id, clip_path, captions, platforms)
    return {"results": results}
