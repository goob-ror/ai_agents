"""
YouTube Shorts generation API router.
Follows the same pattern as chat.py and settings.py.
"""
from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/api/youtube-shorts", tags=["youtube-shorts"])

# In-memory job store — simple enough for single-user use
_jobs: dict = {}
_job_counter = 0


class ShortsRequest(BaseModel):
    youtube_url: str
    num_clips: int = 3
    aspect_ratio: str = "9:16"
    download_format: str = "720"
    language: Optional[str] = None
    provider: Optional[str] = None  # gemini | claude | openai — overrides AI_PROVIDER env


def _run_pipeline(job_id: int, req: ShortsRequest):
    """Blocking pipeline — runs in a thread via BackgroundTasks."""
    import importlib.util, os
    spec = importlib.util.spec_from_file_location(
        "videos_to_clip",
        os.path.join(os.path.dirname(__file__), "..", "..", "ai", "videos-to-clip.py"),
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    generate_shorts = mod.generate_shorts
    _jobs[job_id]["status"] = "running"
    try:
        result = generate_shorts(
            youtube_url=req.youtube_url,
            num_clips=req.num_clips,
            aspect_ratio=req.aspect_ratio,
            download_format=req.download_format,
            language=req.language,
            provider=req.provider,
        )
        _jobs[job_id]["status"] = "done"
        _jobs[job_id]["result"] = {
            "source_path": result["source_path"],
            "shorts": result["shorts"],
            "highlight_count": len(result["highlights"]),
        }
    except Exception as e:
        _jobs[job_id]["status"] = "failed"
        _jobs[job_id]["error"] = str(e)


@router.post("/generate")
def generate(req: ShortsRequest, background_tasks: BackgroundTasks):
    """
    Kick off a shorts generation job.
    Returns a job_id immediately; poll /status/{job_id} for progress.
    """
    global _job_counter
    _job_counter += 1
    job_id = _job_counter
    _jobs[job_id] = {"status": "queued", "request": req.model_dump()}
    background_tasks.add_task(_run_pipeline, job_id, req)
    return {"job_id": job_id, "status": "queued"}


@router.get("/status/{job_id}")
def get_status(job_id: int):
    """Poll job status. Returns status + result/error when done."""
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.get("/jobs")
def list_jobs():
    """List all jobs (most recent first)."""
    return [{"job_id": k, **v} for k, v in sorted(_jobs.items(), reverse=True)]


@router.delete("/jobs/{job_id}")
def delete_job(job_id: int):
    """Remove a job from the in-memory store."""
    if job_id not in _jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    del _jobs[job_id]
    return {"message": "Job removed"}
