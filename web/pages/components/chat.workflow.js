// ── Workflow step handlers ────────────────────────────────────────────────────
// Steps: idle → scouting → picking_topics → finding_videos → picking_videos
//        → clipping → captioning → queuing → done

// ── Step 1: Scout trends ──────────────────────────────────────────────────────

async function workflowScout(agentId, keyword) {
    const wf = getWorkflow(agentId);
    wf.keyword = keyword;
    setWorkflowStep(agentId, 'scouting');
    refreshAgentList();
    statusThinking('SCOUTING...');
    appendTypingIndicator();

    try {
        const data = await apiScout(agentId, keyword);
        wf.options = data.options || [];
        removeTypingIndicator();
        setWorkflowStep(agentId, 'picking_topics');

        pushAssistantMessage(agentId,
            `I found ${wf.options.length} trending angles for **"${keyword}"**. Pick the ones you want to create content for:`
        );
        pushWidgetMessage(agentId, renderTopicPicker(agentId, wf.options));
        renderChatMessages();
        refreshAgentList();
    } catch (err) {
        removeTypingIndicator();
        setWorkflowStep(agentId, 'idle');
        pushAssistantMessage(agentId, `Scout failed: ${err.message}`);
        renderChatMessages();
    }
    statusReady();
}

function renderTopicPicker(agentId, options) {
    const items = options.map(o => `
        <label class="flex items-start gap-3 p-3 border-2 border-foreground/20 dark:border-dark-foreground/20
                       hover:border-foreground dark:hover:border-dark-foreground cursor-pointer transition-all
                       has-[:checked]:border-foreground has-[:checked]:bg-accent/20">
            <input type="checkbox" value="${escapeHtml(o.topic)}" class="topic-pick mt-1 accent-current" />
            <div>
                <div class="font-bold text-sm">${escapeHtml(o.topic)}</div>
                <div class="text-xs text-muted-foreground mt-0.5">${escapeHtml(o.angle)}</div>
                <div class="text-[10px] font-mono text-green-600 mt-1">↑ ${escapeHtml(o.why_viral)}</div>
            </div>
        </label>`).join('');

    return `
        <div class="w-10 h-10 border-2 border-foreground dark:border-dark-foreground bg-foreground dark:bg-dark-primary
                    text-background dark:text-dark-primary-foreground flex-shrink-0 flex items-center justify-center">
            <i data-lucide="list-checks" class="w-5 h-5"></i>
        </div>
        <div class="flex-1 max-w-2xl">
            <div class="space-y-2 mb-4">${items}</div>
            <button onclick="workflowConfirmTopics('${agentId}')"
                class="btn-wb-primary text-xs px-4 py-2">
                <i data-lucide="arrow-right" class="w-3 h-3 mr-1"></i> Find videos for selected topics
            </button>
        </div>`;
}

async function workflowConfirmTopics(agentId) {
    const checked = [...document.querySelectorAll('.topic-pick:checked')].map(el => el.value);
    if (!checked.length) {
        alert('Select at least one topic.');
        return;
    }
    const wf = getWorkflow(agentId);
    wf.selectedTopics = checked;
    setWorkflowStep(agentId, 'finding_videos');
    refreshAgentList();
    statusThinking('FINDING VIDEOS...');
    appendTypingIndicator();

    pushUserMessage(agentId, `Selected: ${checked.join(', ')}`);
    renderChatMessages();

    try {
        const videos = await apiFindVideos(agentId, checked);
        wf.videos = videos;
        removeTypingIndicator();
        setWorkflowStep(agentId, 'picking_videos');

        if (!videos.length) {
            pushAssistantMessage(agentId,
                `No videos found for those topics. Try different keywords or scout again.`
            );
            setWorkflowStep(agentId, 'picking_topics');
        } else {
            pushAssistantMessage(agentId,
                `Found **${videos.length} videos** sorted by views. Pick the ones to clip (top 2 recommended):`
            );
            pushWidgetMessage(agentId, renderVideoPicker(agentId, videos));
        }
        renderChatMessages();
        refreshAgentList();
    } catch (err) {
        removeTypingIndicator();
        setWorkflowStep(agentId, 'picking_topics');
        pushAssistantMessage(agentId, `Couldn't find videos: ${err.message}`);
        renderChatMessages();
    }
    statusReady();
}

// ── Step 2: Pick videos ───────────────────────────────────────────────────────

function renderVideoPicker(agentId, videos) {
    const items = videos.map((v, i) => `
        <label class="flex items-start gap-3 p-3 border-2 border-foreground/20 dark:border-dark-foreground/20
                       hover:border-foreground dark:hover:border-dark-foreground cursor-pointer transition-all
                       has-[:checked]:border-foreground has-[:checked]:bg-accent/20">
            <input type="checkbox" value="${i}" class="video-pick mt-1 accent-current" />
            <div class="flex-1 min-w-0">
                <div class="font-bold text-sm truncate">${escapeHtml(v.title)}</div>
                <div class="text-[10px] font-mono text-muted-foreground mt-0.5">
                    ${escapeHtml(v.channel)} · ${Number(v.views).toLocaleString()} views
                </div>
                <a href="${escapeHtml(v.url)}" target="_blank"
                   class="text-[10px] font-mono underline text-blue-500 mt-0.5 block truncate">
                    ${escapeHtml(v.url)}
                </a>
            </div>
        </label>`).join('');

    return `
        <div class="w-10 h-10 border-2 border-foreground dark:border-dark-foreground bg-foreground dark:bg-dark-primary
                    text-background dark:text-dark-primary-foreground flex-shrink-0 flex items-center justify-center">
            <i data-lucide="film" class="w-5 h-5"></i>
        </div>
        <div class="flex-1 max-w-2xl">
            <div class="space-y-2 mb-4">${items}</div>
            <button onclick="workflowStartClipping('${agentId}')"
                class="btn-wb-primary text-xs px-4 py-2">
                <i data-lucide="scissors" class="w-3 h-3 mr-1"></i> Clip top 2 from selected videos
            </button>
        </div>`;
}

// ── Step 3: Clip ──────────────────────────────────────────────────────────────

async function workflowStartClipping(agentId) {
    const wf = getWorkflow(agentId);
    const checked = [...document.querySelectorAll('.video-pick:checked')].map(el => Number(el.value));
    if (!checked.length) {
        alert('Select at least one video.');
        return;
    }
    wf.selectedVideos = checked.map(i => wf.videos[i]);
    setWorkflowStep(agentId, 'clipping');
    refreshAgentList();

    pushUserMessage(agentId, `Clipping ${wf.selectedVideos.length} video(s)...`);
    renderChatMessages();

    // Process each selected video — top 2 clips each
    const allClips = [];
    for (const video of wf.selectedVideos) {
        statusThinking(`CLIPPING: ${video.title.slice(0, 40)}...`);
        appendTypingIndicator();
        pushAssistantMessage(agentId, `⏳ Starting clip job for: **${video.title}**`);
        renderChatMessages();

        try {
            const job = await apiGenerateClips(video.url, 2);
            pushAssistantMessage(agentId, `Job #${job.job_id} queued. Polling for results...`);
            renderChatMessages();

            const result = await pollUntilDone(job.job_id);
            removeTypingIndicator();

            if (result.status === 'done') {
                const clips = result.result?.shorts || [];
                allClips.push(...clips);
                pushAssistantMessage(agentId, `✅ Got **${clips.length} clip(s)** from "${video.title}"`);
            } else {
                pushAssistantMessage(agentId, `❌ Clipping failed for "${video.title}": ${result.error}`);
            }
            renderChatMessages();
        } catch (err) {
            removeTypingIndicator();
            pushAssistantMessage(agentId, `❌ Error: ${err.message}`);
            renderChatMessages();
        }
    }

    wf.clips = allClips;
    if (!allClips.length) {
        setWorkflowStep(agentId, 'idle');
        pushAssistantMessage(agentId, 'No clips were produced. Try different videos.');
        renderChatMessages();
        statusReady();
        return;
    }

    // Auto-proceed to captioning
    await workflowWriteCaptions(agentId);
}

async function pollUntilDone(jobId, intervalMs = 5000, maxWaitMs = 1800000) {
    const start = Date.now();
    while (Date.now() - start < maxWaitMs) {
        const result = await apiPollJob(jobId);
        if (result.status === 'done' || result.status === 'failed') return result;
        await new Promise(r => setTimeout(r, intervalMs));
    }
    throw new Error('Clip job timed out after 30 minutes.');
}

// ── Step 4: Write captions ────────────────────────────────────────────────────

async function workflowWriteCaptions(agentId) {
    const wf = getWorkflow(agentId);
    setWorkflowStep(agentId, 'captioning');
    refreshAgentList();
    statusThinking('WRITING CAPTIONS...');
    appendTypingIndicator();

    pushAssistantMessage(agentId, `✍️ Writing SEO captions for ${wf.clips.length} clip(s)...`);
    renderChatMessages();

    const captionMap = {};
    for (const clip of wf.clips) {
        try {
            const captions = await apiWriteCaption(agentId, clip);
            captionMap[clip.clip_path || clip.title] = captions;
        } catch (err) {
            captionMap[clip.clip_path || clip.title] = { raw: `Caption failed: ${err.message}` };
        }
    }

    wf.captions = captionMap;
    removeTypingIndicator();
    setWorkflowStep(agentId, 'queuing');

    pushAssistantMessage(agentId, `✅ Captions ready. Review and queue for upload:`);
    pushWidgetMessage(agentId, renderQueuePanel(agentId, wf.clips, captionMap));
    renderChatMessages();
    refreshAgentList();
    statusReady();
}

// ── Step 5: Queue for upload ──────────────────────────────────────────────────

function renderQueuePanel(agentId, clips, captionMap) {
    const clipCards = clips.map((clip, i) => {
        const key = clip.clip_path || clip.title;
        const caps = captionMap[key] || {};
        return `
            <div class="border-2 border-foreground/20 dark:border-dark-foreground/20 p-4 space-y-3">
                <div class="font-bold text-sm">${escapeHtml(clip.title || `Clip ${i + 1}`)}</div>
                <div class="text-[10px] font-mono text-muted-foreground">${escapeHtml(clip.clip_path || '')}</div>
                <div class="space-y-1">
                    ${['tiktok','instagram','youtube'].map(p => caps[p] ? `
                        <div>
                            <span class="badge-wb text-[9px] mr-1">${p}</span>
                            <span class="text-[10px] text-muted-foreground">${escapeHtml(caps[p].slice(0, 80))}…</span>
                        </div>` : '').join('')}
                </div>
                <div class="flex gap-2 flex-wrap">
                    <label class="text-[10px] font-mono text-muted-foreground">Schedule (optional):</label>
                    <input type="datetime-local" id="schedule-${i}"
                        class="text-[10px] font-mono border border-foreground/30 px-2 py-1 bg-card dark:bg-dark-card" />
                </div>
                <div class="flex gap-2">
                    <button onclick="workflowQueueClip('${agentId}', ${i})"
                        class="btn-wb-primary text-xs px-3 py-1">
                        <i data-lucide="upload-cloud" class="w-3 h-3 mr-1"></i> Queue Upload
                    </button>
                    <button onclick="workflowQueueClip('${agentId}', ${i}, true)"
                        class="btn-wb-outline text-xs px-3 py-1">
                        <i data-lucide="zap" class="w-3 h-3 mr-1"></i> Upload Now
                    </button>
                </div>
            </div>`;
    }).join('');

    return `
        <div class="w-10 h-10 border-2 border-foreground dark:border-dark-foreground bg-foreground dark:bg-dark-primary
                    text-background dark:text-dark-primary-foreground flex-shrink-0 flex items-center justify-center">
            <i data-lucide="upload-cloud" class="w-5 h-5"></i>
        </div>
        <div class="flex-1 max-w-2xl space-y-4">${clipCards}</div>`;
}

async function workflowQueueClip(agentId, clipIndex, uploadNow = false) {
    const wf = getWorkflow(agentId);
    const clip = wf.clips[clipIndex];
    const key = clip.clip_path || clip.title;
    const captions = wf.captions[key] || {};
    const scheduleInput = document.getElementById(`schedule-${clipIndex}`);
    const scheduleTime = (!uploadNow && scheduleInput?.value) ? new Date(scheduleInput.value).toISOString() : null;

    statusThinking('QUEUING...');
    try {
        const result = await apiQueueClip(
            clip.clip_path || '',
            clip.title || `Clip ${clipIndex + 1}`,
            captions,
            ['tiktok', 'instagram', 'youtube'],
            scheduleTime,
        );
        pushAssistantMessage(agentId,
            scheduleTime
                ? `📅 Clip queued for upload at ${scheduleInput.value}.`
                : `🚀 Clip sent for immediate upload. Status: ${result.status}`
        );
        renderChatMessages();
    } catch (err) {
        pushAssistantMessage(agentId, `Queue failed: ${err.message}`);
        renderChatMessages();
    }
    statusReady();
}

// ── Workflow trigger detection ────────────────────────────────────────────────
// Called from the main sendChatMessage — detects scout intent

function detectWorkflowIntent(message) {
    const lower = message.toLowerCase();
    const scoutTriggers = ['scout', 'trend', 'find', 'search', 'what\'s trending', 'viral', 'look for', 'research'];
    return scoutTriggers.some(t => lower.includes(t));
}

function extractKeyword(message) {
    // Strip common trigger words and return the core topic
    return message
        .replace(/scout|trend|find|search|what'?s trending|viral|look for|research/gi, '')
        .replace(/[^\w\s]/g, '')
        .trim() || message.trim();
}
