function renderCronJobSettings() {
    const container = document.getElementById('main-content');
    if (!container) return;

    const jobs = [
        { id: 1, name: 'Tokyo Scouting Run', schedule: '0 */4 * * *', nextRun: '1h 20m', status: 'active' },
        { id: 2, name: 'LA Engagement Pulse', schedule: '0 */2 * * *', nextRun: '45m', status: 'active' },
        { id: 3, name: 'Global Trend Sync', schedule: '0 0 * * *', nextRun: '12h', status: 'paused' },
    ];

    container.innerHTML = `
        <section class="mb-10">
            <h2 class="text-4xl md:text-6xl font-heading font-bold tracking-tighter leading-none">
                Scheduling <span class="hand-underline">Clockwork</span>.
            </h2>
            <p class="mt-4 text-muted-foreground text-lg max-w-2xl leading-relaxed">
                Define the heartbeat of your automation. Set exact intervals for scouting and posting tasks.
            </p>
        </section>

        <div class="grid grid-cols-1 gap-6">
            <div class="whiteboard-card">
                <div class="flex items-center justify-between mb-6 pb-4 border-b-2 border-foreground/10 dark:border-dark-foreground/10">
                    <h3 class="font-bold text-xl uppercase tracking-tight">Active Schedules</h3>
                    <button class="btn-wb-primary text-xs py-1 px-3">
                        <i data-lucide="plus" class="w-3 h-3 mr-1"></i> New Job
                    </button>
                </div>

                <div class="space-y-4">
                    ${jobs.map(job => `
                        <div class="border-2 border-foreground dark:border-dark-foreground p-4 flex flex-col md:flex-row md:items-center justify-between gap-4">
                            <div class="flex items-center gap-4">
                                <div class="w-10 h-10 border-2 border-foreground dark:border-dark-foreground flex items-center justify-center bg-accent/10">
                                    <i data-lucide="clock" class="w-5 h-5"></i>
                                </div>
                                <div>
                                    <div class="font-bold text-lg">${job.name}</div>
                                    <div class="text-xs font-mono text-muted-foreground">${job.schedule}</div>
                                </div>
                            </div>

                            <div class="flex items-center gap-8">
                                <div class="text-right">
                                    <div class="text-[9px] uppercase font-black text-muted-foreground mb-1">Next Run In</div>
                                    <div class="font-mono font-bold">${job.nextRun}</div>
                                </div>
                                <div class="flex gap-2">
                                    <button class="btn-wb-outline p-2 ${job.status === 'paused' ? 'opacity-50' : ''}">
                                        <i data-lucide="${job.status === 'active' ? 'pause' : 'play'}" class="w-4 h-4"></i>
                                    </button>
                                    <button class="btn-wb-outline p-2">
                                        <i data-lucide="edit-3" class="w-4 h-4"></i>
                                    </button>
                                    <button class="btn-wb-outline p-2 text-destructive border-destructive hover:bg-destructive/10">
                                        <i data-lucide="trash-2" class="w-4 h-4"></i>
                                    </button>
                                </div>
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>

            <div class="whiteboard-card bg-muted/20">
                <h3 class="font-bold text-lg mb-4 flex items-center gap-2">
                    <i data-lucide="info" class="w-4 h-4"></i> Cron Reference
                </h3>
                <div class="grid grid-cols-2 md:grid-cols-4 gap-4 text-[10px] font-mono uppercase">
                    <div class="p-2 border border-foreground/20">
                        <div class="font-black mb-1">Minutely</div>
                        <div class="text-muted-foreground">* * * * *</div>
                    </div>
                    <div class="p-2 border border-foreground/20">
                        <div class="font-black mb-1">Hourly</div>
                        <div class="text-muted-foreground">0 * * * *</div>
                    </div>
                    <div class="p-2 border border-foreground/20">
                        <div class="font-black mb-1">Daily</div>
                        <div class="text-muted-foreground">0 0 * * *</div>
                    </div>
                    <div class="p-2 border border-foreground/20">
                        <div class="font-black mb-1">Weekly</div>
                        <div class="text-muted-foreground">0 0 * * 0</div>
                    </div>
                </div>
            </div>
        </div>
    `;

    lucide.createIcons();
}

// ── Settings Page ─────────────────────────────────────────────────────────────
function renderSettings() {
    const container = document.getElementById('main-content');
    if (!container) return;

    container.innerHTML = `
        <section class="mb-10">
            <h2 class="text-4xl md:text-6xl font-heading font-bold tracking-tighter leading-none">
                App <span class="hand-underline">Settings</span>.
            </h2>
            <p class="mt-4 text-muted-foreground text-lg max-w-2xl leading-relaxed">
                Configure your AI model API keys. Keys are encrypted before storage.
            </p>
        </section>

        <div class="grid grid-cols-1 gap-6 max-w-2xl">
            <!-- API Keys Card -->
            <div class="whiteboard-card">
                <div class="flex items-center justify-between mb-6 pb-4 border-b-2 border-foreground/10 dark:border-dark-foreground/10">
                    <h3 class="font-bold text-xl uppercase tracking-tight flex items-center gap-2">
                        <i data-lucide="key" class="w-5 h-5"></i> API Keys
                    </h3>
                    <div class="badge-wb bg-green-500/10 text-green-600 border-green-600">
                        <i data-lucide="lock" class="w-3 h-3 mr-1"></i> Encrypted
                    </div>
                </div>

                <div class="space-y-6" id="api-keys-form">
                    ${renderApiKeyField('gemini_api_key', 'Gemini API Key', 'gemini', 'Get from Google AI Studio')}
                    ${renderApiKeyField('claude_api_key', 'Claude API Key', 'claude', 'Get from console.anthropic.com')}
                    ${renderApiKeyField('openai_api_key', 'OpenAI API Key', 'openai', 'Get from platform.openai.com')}
                </div>

                <div class="mt-6 pt-6 border-t-2 border-foreground/10 dark:border-dark-foreground/10">
                    <label class="text-[10px] font-black uppercase tracking-widest text-muted-foreground mb-2 block">
                        Active AI Provider (for YouTube Shorts)
                    </label>
                    <div class="flex gap-2">
                        <select id="input-ai_provider"
                            class="flex-1 bg-card dark:bg-dark-card border-2 border-foreground dark:border-dark-foreground p-3 text-sm font-mono focus:outline-none shadow-wb-sm">
                            <option value="gemini">Gemini</option>
                            <option value="claude">Claude</option>
                            <option value="openai">OpenAI</option>
                        </select>
                        <button onclick="saveApiKey('ai_provider')" class="btn-wb-primary px-4 text-xs flex-shrink-0">
                            <i data-lucide="save" class="w-4 h-4 mr-1"></i> Save
                        </button>
                    </div>
                    <div id="status-ai_provider" class="mt-1 text-[10px] font-mono hidden"></div>
                </div>

                <div id="settings-message" class="mt-4 hidden"></div>
            </div>

            <!-- Info Card -->
            <div class="whiteboard-card bg-muted/20">
                <h3 class="font-bold text-sm mb-3 flex items-center gap-2 uppercase">
                    <i data-lucide="shield" class="w-4 h-4"></i> Security Note
                </h3>
                <p class="text-xs text-muted-foreground leading-relaxed">
                    API keys are encrypted using Fernet symmetric encryption before being stored in the database.
                    The encryption key lives in your <span class="font-mono bg-muted px-1">.env</span> file and never leaves your server.
                </p>
            </div>
        </div>
    `;

    lucide.createIcons();
    loadExistingKeys();
}

function renderApiKeyField(key, label, icon, hint) {
    return `
        <div>
            <label class="text-[10px] font-black uppercase tracking-widest text-muted-foreground mb-2 block">${label}</label>
            <div class="flex gap-2">
                <div class="relative flex-1">
                    <input type="password" id="input-${key}" placeholder="Enter your ${label}..."
                        class="w-full bg-card dark:bg-dark-card border-2 border-foreground dark:border-dark-foreground p-3 pr-10 text-sm font-mono focus:outline-none shadow-wb-sm transition-all focus:-translate-x-0.5 focus:-translate-y-0.5" />
                    <button onclick="toggleKeyVisibility('${key}')" class="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground">
                        <i data-lucide="eye" id="eye-${key}" class="w-4 h-4"></i>
                    </button>
                </div>
                <button onclick="saveApiKey('${key}')" class="btn-wb-primary px-4 text-xs flex-shrink-0">
                    <i data-lucide="save" class="w-4 h-4 mr-1"></i> Save
                </button>
            </div>
            <p class="text-[10px] text-muted-foreground font-mono mt-1">${hint}</p>
            <div id="status-${key}" class="mt-1 text-[10px] font-mono hidden"></div>
        </div>
    `;
}

function toggleKeyVisibility(key) {
    const input = document.getElementById('input-' + key);
    const icon = document.getElementById('eye-' + key);
    if (!input) return;
    if (input.type === 'password') {
        input.type = 'text';
        icon.setAttribute('data-lucide', 'eye-off');
    } else {
        input.type = 'password';
        icon.setAttribute('data-lucide', 'eye');
    }
    lucide.createIcons();
}

async function loadExistingKeys() {
    const keys = ['gemini_api_key', 'claude_api_key', 'openai_api_key'];
    for (const key of keys) {
        try {
            const res = await fetch(`/api/settings/${key}`);
            if (res.ok) {
                const data = await res.json();
                const input = document.getElementById(`input-${key}`);
                if (input && data.value) {
                    input.value = data.value;
                    showKeyStatus(key, '✓ Key loaded from database', 'text-green-600');
                }
            }
        } catch (_) {}
    }
    // Load active provider
    try {
        const res = await fetch('/api/settings/ai_provider');
        if (res.ok) {
            const data = await res.json();
            const sel = document.getElementById('input-ai_provider');
            if (sel && data.value) sel.value = data.value.toLowerCase();
        }
    } catch (_) {}
}

async function saveApiKey(key) {
    const input = document.getElementById('input-' + key);
    const value = input?.value.trim();
    if (!value) {
        showKeyStatus(key, '✗ Please enter a value', 'text-destructive');
        return;
    }

    showKeyStatus(key, 'Saving...', 'text-muted-foreground');

    try {
        const res = await fetch('/api/settings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ key, value, encrypt: true })
        });

        if (res.ok) {
            showKeyStatus(key, '✓ Saved & encrypted successfully', 'text-green-600');
        } else {
            const err = await res.json();
            showKeyStatus(key, '✗ ' + (err.detail || 'Save failed'), 'text-destructive');
        }
    } catch (_) {
        showKeyStatus(key, '✗ Network error', 'text-destructive');
    }
}

function showKeyStatus(key, message, colorClass) {
    const el = document.getElementById('status-' + key);
    if (!el) return;
    el.className = 'mt-1 text-[10px] font-mono ' + colorClass;
    el.textContent = message;
    el.classList.remove('hidden');
}
