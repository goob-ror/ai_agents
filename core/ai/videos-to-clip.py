import json
import os
import re
import subprocess
from typing import Callable, Dict, List, Optional

from dotenv import load_dotenv

load_dotenv()

# ── Config ────────────────────────────────────────────────────────────────────

OUTPUT_DIR = os.getenv("LOCAL_OUTPUT_DIR", "output")
WHISPER_MODEL = os.getenv("LOCAL_WHISPER_MODEL", "base")   # tiny/base/small
WHISPER_DEVICE = os.getenv("LOCAL_WHISPER_DEVICE", "auto") # auto/cpu/cuda
AI_PROVIDER = os.getenv("AI_PROVIDER", "gemini").lower()   # gemini/claude/openai

# Chunking constants (same as upstream)
CHUNK_SIZE_SECONDS = 1200
LONG_VIDEO_THRESHOLD = 1800
CHUNK_OVERLAP_SECONDS = 60

# ── Prompts (ported from upstream highlights.py) ──────────────────────────────

CONTENT_TYPE_PROMPT = (
    "Analyze this video transcript sample and classify the content type. "
    "Choose one: podcast, interview, tutorial, lecture, commentary, debate, vlog, other. "
    "Also estimate content density: low (mostly filler/chit-chat), medium, or high (dense info/stories). "
    'Respond with JSON only: {"content_type": "...", "density": "..."}'
)

VIRALITY_CRITERIA = """
Virality signals to prioritize (ranked by impact):
1. HOOK MOMENTS — statements that create immediate curiosity
2. EMOTIONAL PEAKS — genuine surprise, laughter, anger, vulnerability, excitement
3. OPINION BOMBS — strong, polarizing or counter-intuitive statements
4. REVELATION MOMENTS — surprising facts, stats, or confessions
5. CONFLICT/TENSION — disagreement, pushback, or a problem being confronted
6. QUOTABLE ONE-LINERS — a sentence that works as a standalone quote card
7. STORY PEAKS — the climax or twist of an anecdote
8. PRACTICAL VALUE — a concrete tip, hack, or insight the viewer can immediately apply
"""

HIGHLIGHT_SYSTEM_PROMPT = """You are an elite short-form video editor who has studied thousands of viral clips on TikTok, Instagram Reels, and YouTube Shorts.

{virality_criteria}

Content type: {content_type} | Density: {density}

Rules:
- Every highlight must open with a strong HOOK line
- Duration sweet spot: 45-90 seconds. Shorter (20-44s) only for a perfect one-liner. Longer (91-180s) only when a story arc needs full context
- Never cut mid-sentence or mid-thought
- Clips must not overlap significantly
- Score 0-100 on viral potential
- Generate at least {min_clips} highlights
- For each highlight, identify the best "hook_sentence" — the opening line that stops scrolling
- Explain in one sentence why this clip is viral ("virality_reason")

Respond ONLY with valid JSON (no markdown, no explanation):
{{"highlights":[{{"title":"string","start_time":float,"end_time":float,"score":int,"hook_sentence":"string","virality_reason":"string"}}]}}"""


# ── Key helpers ───────────────────────────────────────────────────────────────

RETRY_STATUSES = {429, 500, 502, 503, 504}
MAX_RETRIES = 3


def _get_key(env_var: str) -> str:
    """Read an env var and decrypt it if it was stored encrypted."""
    from core.security.encryption import decrypt_api_key
    raw = os.getenv(env_var, "").strip()
    if not raw:
        return ""
    try:
        return decrypt_api_key(raw)
    except Exception:
        return raw


def _with_retry(fn, label: str):
    """Retry fn() up to MAX_RETRIES times on transient HTTP errors (exponential backoff)."""
    import time
    import httpx
    last_err = None
    for attempt in range(MAX_RETRIES):
        try:
            return fn()
        except httpx.HTTPStatusError as e:
            last_err = e
            if e.response.status_code not in RETRY_STATUSES:
                raise RuntimeError(f"{label} error {e.response.status_code}: {e.response.text[:200]}")
            wait = 2 ** (attempt + 1)
            print(f"[videos-to-clip] {label} {e.response.status_code} — retry {attempt + 1}/{MAX_RETRIES} in {wait}s", flush=True)
            time.sleep(wait)
        except Exception as e:
            last_err = e
            wait = 2 ** (attempt + 1)
            print(f"[videos-to-clip] {label} error — retry {attempt + 1}/{MAX_RETRIES} in {wait}s: {e}", flush=True)
            time.sleep(wait)
    raise RuntimeError(f"{label} failed after {MAX_RETRIES} retries: {last_err}")


# ── Multi-provider LLM callers ────────────────────────────────────────────────

def _call_gemini(prompt: str) -> str:
    import httpx
    key = _get_key("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY not set. Add it in Settings.")
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

    def _call():
        resp = httpx.post(
            f"{url}?key={key}",
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=120,
        )
        resp.raise_for_status()
        return resp.json()["candidates"][0]["content"]["parts"][0]["text"]

    return _with_retry(_call, "Gemini")


def _call_claude(prompt: str) -> str:
    import httpx
    key = _get_key("CLAUDE_API_KEY")
    if not key:
        raise RuntimeError("CLAUDE_API_KEY not set. Add it in Settings.")
    model = os.getenv("CLAUDE_MODEL", "claude-3-5-haiku-20241022")

    def _call():
        resp = httpx.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                     "content-type": "application/json"},
            json={"model": model, "max_tokens": 4096,
                  "messages": [{"role": "user", "content": prompt}]},
            timeout=120,
        )
        resp.raise_for_status()
        return resp.json()["content"][0]["text"]

    return _with_retry(_call, "Claude")


def _call_openai(prompt: str) -> str:
    import httpx
    key = _get_key("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("OPENAI_API_KEY not set. Add it in Settings.")
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    def _call():
        resp = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={"model": model, "temperature": 0.7,
                  "messages": [{"role": "user", "content": prompt}]},
            timeout=120,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

    return _with_retry(_call, "OpenAI")


def get_llm_fn(provider: Optional[str] = None) -> Callable[[str], str]:
    """Return the LLM callable for the given provider (defaults to AI_PROVIDER env)."""
    p = (provider or AI_PROVIDER).lower()
    if p == "gemini":
        return _call_gemini
    if p == "claude":
        return _call_claude
    if p == "openai":
        return _call_openai
    raise ValueError(f"Unknown AI provider: {p!r}. Use gemini, claude, or openai.")


# ── JSON parsing ──────────────────────────────────────────────────────────────

def _parse_json(raw: str) -> Dict:
    text = raw.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end != -1:
            return json.loads(text[start:end + 1])
        raise


# ── Download ──────────────────────────────────────────────────────────────────

def download(youtube_url: str, fmt: str = "720") -> str:
    try:
        import yt_dlp  # type: ignore
    except ImportError:
        raise RuntimeError("yt-dlp not installed. Run: pip install yt-dlp")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    height = int(fmt) if fmt.isdigit() else 720
    ydl_opts = {
        "format": (
            f"bestvideo[height<={height}][ext=mp4]+bestaudio[ext=m4a]/"
            f"best[height<={height}][ext=mp4]/best"
        ),
        "outtmpl": os.path.join(OUTPUT_DIR, "source_%(id)s.%(ext)s"),
        "merge_output_format": "mp4",
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
    }
    print(f"[download] {youtube_url} @ {fmt}p", flush=True)
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(youtube_url, download=True)
        path = ydl.prepare_filename(info)
        if not os.path.exists(path):
            stem, _ = os.path.splitext(path)
            for ext in (".mp4", ".mkv", ".webm"):
                if os.path.exists(stem + ext):
                    path = stem + ext
                    break
    print(f"[download] saved: {path}", flush=True)
    return path


# ── Transcribe ────────────────────────────────────────────────────────────────

def transcribe(media_path: str, language: Optional[str] = None) -> Dict:
    try:
        from faster_whisper import WhisperModel  # type: ignore
    except ImportError:
        raise RuntimeError("faster-whisper not installed. Run: pip install faster-whisper")

    device = WHISPER_DEVICE
    if device == "auto":
        try:
            import torch  # type: ignore
            device = "cuda" if torch.cuda.is_available() else "cpu"
        except ImportError:
            device = "cpu"

    compute_type = "float16" if device == "cuda" else "int8"
    print(f"[transcribe] whisper model={WHISPER_MODEL} device={device}", flush=True)

    model = WhisperModel(WHISPER_MODEL, device=device, compute_type=compute_type)
    segments_iter, info = model.transcribe(
        media_path,
        language=language,
        beam_size=5,
        vad_filter=True,
        condition_on_previous_text=False,
    )
    segments = [
        {"start": float(s.start), "end": float(s.end), "text": (s.text or "").strip()}
        for s in segments_iter
    ]
    duration = float(getattr(info, "duration", 0.0)) or (segments[-1]["end"] if segments else 0.0)
    print(f"[transcribe] {len(segments)} segments, {duration:.0f}s", flush=True)
    return {"duration": duration, "segments": segments}


# ── Highlight detection ───────────────────────────────────────────────────────

def _build_text(transcript: Dict) -> str:
    return "\n".join(
        f"[{s['start']:.1f}s] {s['text'].strip()}"
        for s in transcript.get("segments", [])
    )


def _detect_content_type(transcript: Dict, llm_fn: Callable) -> Dict:
    sample = " ".join(s["text"] for s in transcript.get("segments", [])[:25])[:3000]
    try:
        raw = llm_fn(f"{CONTENT_TYPE_PROMPT}\n\nTranscript sample:\n{sample}")
        return _parse_json(raw)
    except Exception:
        return {"content_type": "other", "density": "medium"}


def _call_highlight_llm(
    text: str, content_info: Dict, duration: float, num_clips: int,
    is_chunk: bool, llm_fn: Callable,
) -> Dict:
    target = max(num_clips * 2, 5)
    natural_max = max(2 if is_chunk else 3, int(duration / 90))
    min_clips = min(target, natural_max, 8)
    prompt = HIGHLIGHT_SYSTEM_PROMPT.format(
        virality_criteria=VIRALITY_CRITERIA,
        content_type=content_info.get("content_type", "other"),
        density=content_info.get("density", "medium"),
        min_clips=min_clips,
    ) + f"\n\nTranscript:\n{text}"
    return _parse_json(llm_fn(prompt))


def _dedupe(highlights: List[Dict]) -> List[Dict]:
    highlights = sorted(highlights, key=lambda x: int(x.get("score", 0)), reverse=True)
    kept: List[Dict] = []
    for h in highlights:
        h_start, h_end = float(h["start_time"]), float(h["end_time"])
        h_dur = h_end - h_start
        if not any(
            min(h_end, float(k["end_time"])) - max(h_start, float(k["start_time"])) > 0.5 * h_dur
            for k in kept
        ):
            kept.append(h)
    return kept


def _chunk_transcript(transcript: Dict) -> List[Dict]:
    segments = transcript.get("segments", [])
    duration = transcript.get("duration", segments[-1]["end"] if segments else 0)
    chunks, start = [], 0
    while start < duration:
        end = min(start + CHUNK_SIZE_SECONDS, duration)
        chunk_segs = [s for s in segments if s["start"] >= start and s["end"] <= end + CHUNK_OVERLAP_SECONDS]
        if chunk_segs:
            chunk = {**transcript, "segments": chunk_segs, "duration": end - start, "_offset": start}
            chunks.append(chunk)
        start += CHUNK_SIZE_SECONDS - CHUNK_OVERLAP_SECONDS
    return chunks


def get_highlights(transcript: Dict, num_clips: int = 3, llm_fn: Optional[Callable] = None) -> Dict:
    llm_fn = llm_fn or get_llm_fn()
    duration = transcript.get("duration", 0)
    content_info = _detect_content_type(transcript, llm_fn)
    print(f"[highlights] content={content_info.get('content_type')} density={content_info.get('density')} duration={duration:.0f}s", flush=True)

    if duration >= LONG_VIDEO_THRESHOLD:
        chunks = _chunk_transcript(transcript)
        print(f"[highlights] long video — {len(chunks)} chunks", flush=True)
        all_highlights: List[Dict] = []
        for i, chunk in enumerate(chunks):
            offset = chunk.get("_offset", 0)
            result = _call_highlight_llm(_build_text(chunk), content_info, chunk["duration"], num_clips, True, llm_fn)
            for h in result.get("highlights", []):
                h["start_time"] = float(h["start_time"]) + offset
                h["end_time"] = float(h["end_time"]) + offset
                all_highlights.append(h)
        highlights = _dedupe(all_highlights)
    else:
        result = _call_highlight_llm(_build_text(transcript), content_info, duration, num_clips, False, llm_fn)
        highlights = _dedupe(result.get("highlights", []))

    return {"highlights": highlights}


# ── Clip / crop ───────────────────────────────────────────────────────────────

def _cut_subclip(source: str, start: float, end: float, out: str) -> str:
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", source,
        "-ss", f"{start:.3f}", "-to", f"{end:.3f}",
        "-c:v", "libx264", "-preset", "fast", "-crf", "20",
        "-c:a", "aac", "-b:a", "128k",
        out,
    ], check=True)
    return out


def _reframe_vertical(in_path: str, out_path: str, aspect_ratio: str) -> str:
    try:
        import cv2  # type: ignore
    except ImportError:
        raise RuntimeError("opencv-python not installed. Run: pip install opencv-python")

    def _ratio(ar: str) -> float:
        try:
            w, h = ar.split(":")
            return float(w) / float(h)
        except Exception:
            return 9.0 / 16.0

    target_ratio = _ratio(aspect_ratio)
    cap = cv2.VideoCapture(in_path)
    src_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    src_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0

    if target_ratio < src_w / src_h:
        crop_h, crop_w = src_h, int(src_h * target_ratio)
    else:
        crop_w, crop_h = src_w, int(src_w / target_ratio)
    crop_w = max(2, crop_w - crop_w % 2)
    crop_h = max(2, crop_h - crop_h % 2)

    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    silent_path = out_path + ".silent.mp4"
    writer = cv2.VideoWriter(silent_path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (crop_w, crop_h))

    last_center, smoothing = None, 0.15
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(40, 40))
        if len(faces) > 0:
            x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
            cx, cy = x + w // 2, y + h // 2
            if last_center is None:
                last_center = (cx, cy)
            else:
                lx, ly = last_center
                last_center = (int(lx + (cx - lx) * smoothing), int(ly + (cy - ly) * smoothing))
        if last_center is None:
            last_center = (src_w // 2, src_h // 2)
        cx, cy = last_center
        x0 = max(0, min(src_w - crop_w, cx - crop_w // 2))
        y0 = max(0, min(src_h - crop_h, cy - crop_h // 2))
        writer.write(frame[y0:y0 + crop_h, x0:x0 + crop_w])

    cap.release()
    writer.release()

    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", silent_path, "-i", in_path,
        "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
        "-map", "0:v:0", "-map", "1:a:0?", "-shortest",
        out_path,
    ], check=True)
    os.remove(silent_path)
    return out_path


def crop_highlights(source_path: str, highlights: List[Dict], aspect_ratio: str = "9:16") -> List[Dict]:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    results = []
    for i, h in enumerate(highlights, 1):
        out_path = os.path.join(OUTPUT_DIR, f"short_{i:02d}.mp4")
        cut_path = out_path + ".cut.mp4"
        print(f"[clip] {i}/{len(highlights)}: {h.get('title', '(untitled)')}", flush=True)
        try:
            _cut_subclip(source_path, float(h["start_time"]), float(h["end_time"]), cut_path)
            _reframe_vertical(cut_path, out_path, aspect_ratio)
            results.append({**h, "clip_path": out_path})
        except Exception as e:
            print(f"[clip] {i} failed: {e}", flush=True)
            results.append({**h, "clip_path": None, "error": str(e)})
        finally:
            if os.path.exists(cut_path):
                os.remove(cut_path)
    return results


# ── Main pipeline entry point ─────────────────────────────────────────────────

def generate_shorts(
    youtube_url: str,
    num_clips: int = 3,
    aspect_ratio: str = "9:16",
    download_format: str = "720",
    language: Optional[str] = None,
    provider: Optional[str] = None,
) -> Dict:
    """
    Full local pipeline: download → transcribe → highlight → crop.

    Args:
        youtube_url:     YouTube video URL.
        num_clips:       How many shorts to produce.
        aspect_ratio:    e.g. "9:16" for TikTok/Reels/Shorts.
        download_format: Source resolution ("360"/"480"/"720"/"1080").
        language:        ISO-639-1 code to force Whisper language, or None for auto.
        provider:        "gemini" | "claude" | "openai" — overrides AI_PROVIDER env.

    Returns dict with keys: source_path, transcript, highlights, shorts.
    """
    llm_fn = get_llm_fn(provider)

    source_path = download(youtube_url, fmt=download_format)

    transcript = transcribe(source_path, language=language)
    if not transcript["segments"]:
        raise RuntimeError("Whisper produced no segments — video may have no detectable speech.")

    highlights_result = get_highlights(transcript, num_clips=num_clips, llm_fn=llm_fn)
    all_highlights: List[Dict] = highlights_result.get("highlights", [])
    if not all_highlights:
        raise RuntimeError("Highlight generator returned zero clips.")

    top = sorted(all_highlights, key=lambda h: int(h.get("score", 0)), reverse=True)[:num_clips]
    print(f"[pipeline] cropping top {len(top)} of {len(all_highlights)} candidates", flush=True)

    shorts = crop_highlights(source_path, top, aspect_ratio=aspect_ratio)

    return {
        "source_path": source_path,
        "transcript": transcript,
        "highlights": all_highlights,
        "shorts": shorts,
    }
