// ── Shared state & agent config ───────────────────────────────────────────────

const AGENTS = [
    { id: 'tokyo',  name: 'Tokyo Trends',  flag: '🇯🇵', model: 'gemini', status: 'active' },
    { id: 'la',     name: 'LA Hype',       flag: '🇺🇸', model: 'gemini', status: 'idle'   },
    { id: 'mumbai', name: 'Mumbai Reels',  flag: '🇮🇳', model: 'gemini', status: 'idle'   },
];

const chatState = {
    activeAgent: null,
    // { agentId: [{role, content, time, agent?}] }
    histories: {},
    // Workflow state per agent
    // step: idle | scouting | picking_topics | finding_videos | picking_videos
    //       | clipping | captioning | queuing | done
    workflow: {},
};

function getWorkflow(agentId) {
    if (!chatState.workflow[agentId]) {
        chatState.workflow[agentId] = {
            step: 'idle',
            keyword: '',
            options: [],          // topic options from scout
            selectedTopics: [],   // topics user picked
            videos: [],           // videos found for topics
            selectedVideos: [],   // videos user picked
            jobId: null,          // clipping job id
            clips: [],            // finished clips
            captions: {},         // { tiktok, instagram, youtube }
        };
    }
    return chatState.workflow[agentId];
}

function setWorkflowStep(agentId, step) {
    getWorkflow(agentId).step = step;
}
