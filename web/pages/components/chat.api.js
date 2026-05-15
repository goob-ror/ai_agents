// ── API calls ─────────────────────────────────────────────────────────────────

async function apiChat(agentId, message) {
    const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ agent_id: agentId, message }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Chat failed');
    return data.response;
}

async function apiScout(agentId, keyword) {
    const res = await fetch('/api/chat/scout', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ agent_id: agentId, keyword }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Scout failed');
    return data; // { keyword, region, options, raw_trending }
}

async function apiFindVideos(agentId, topics) {
    const res = await fetch('/api/chat/find-videos', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ agent_id: agentId, topics }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Find videos failed');
    return data.videos; // array of video objects
}

async function apiGenerateClips(youtubeUrl, numClips = 2, provider = null) {
    const res = await fetch('/api/youtube-shorts/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ youtube_url: youtubeUrl, num_clips: numClips, provider }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Clip generation failed');
    return data; // { job_id, status }
}

async function apiPollJob(jobId) {
    const res = await fetch(`/api/youtube-shorts/status/${jobId}`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Status check failed');
    return data; // { status, result?, error? }
}

async function apiWriteCaption(agentId, clip) {
    const res = await fetch('/api/chat/caption', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            agent_id: agentId,
            clip_title: clip.title || 'Untitled',
            hook_sentence: clip.hook_sentence || '',
            virality_reason: clip.virality_reason || '',
            platforms: ['tiktok', 'instagram', 'youtube'],
        }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Caption failed');
    return data.captions; // { tiktok, instagram, youtube }
}

async function apiQueueClip(clipPath, clipTitle, captions, platforms, scheduleTime = null) {
    const res = await fetch('/api/workflow/queue', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            clip_path: clipPath,
            clip_title: clipTitle,
            captions,
            platforms,
            schedule_time: scheduleTime,
        }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Queue failed');
    return data;
}
