// ── Message rendering & sidebar ───────────────────────────────────────────────

function renderAgentButton(agent) {
    const isActive = chatState.activeAgent === agent.id;
    const msgCount = (chatState.histories[agent.id] || []).length;
    const wf = getWorkflow(agent.id);
    const stepLabel = wf.step !== 'idle' ? wf.step.replace(/_/g, ' ').toUpperCase() : (msgCount > 0 ? msgCount + ' msgs' : agent.status.toUpperCase());

    return `
        <button onclick="switchAgent('${agent.id}')"
            class="w-full text-left p-3 whiteboard-card-sm border-2 transition-all
                   ${isActive
                       ? 'border-foreground dark:border-dark-primary bg-foreground text-background dark:bg-dark-primary dark:text-dark-primary-foreground'
                       : 'border-transparent hover:border-foreground dark:hover:border-dark-foreground'}">
            <div class="flex items-center gap-3">
                <div class="w-8 h-8 border ${isActive ? 'border-background dark:border-dark-primary-foreground' : 'border-foreground/20 dark:border-dark-foreground/20'} flex items-center justify-center">
                    ${agent.flag}
                </div>
                <div class="flex-1 min-w-0">
                    <div class="font-bold text-sm">${agent.name}</div>
                    <div class="text-[9px] font-mono ${isActive ? 'opacity-70' : 'text-muted-foreground'} uppercase truncate">
                        ${agent.model.toUpperCase()} · ${stepLabel}
                    </div>
                </div>
            </div>
        </button>`;
}

function refreshAgentList() {
    const list = document.getElementById('agent-list');
    if (list) list.innerHTML = AGENTS.map(a => renderAgentButton(a)).join('');
    lucide.createIcons();
}

function renderChatMessages() {
    const inner = document.getElementById('messages-inner');
    if (!inner) return;
    const history = chatState.histories[chatState.activeAgent] || [];

    if (history.length === 0) {
        const agent = AGENTS.find(a => a.id === chatState.activeAgent);
        inner.innerHTML = `
            <div class="flex flex-col items-center justify-center py-20 text-center gap-4 opacity-50">
                <div class="text-5xl">${agent?.flag}</div>
                <div class="font-bold text-lg">${agent?.name} is ready</div>
                <div class="text-xs text-muted-foreground font-mono uppercase">
                    Type a topic to scout trends, or just chat freely.
                </div>
            </div>`;
        return;
    }

    inner.innerHTML = history.map(msg => {
        if (msg.role === 'user') {
            return `
                <div class="flex gap-4 flex-row-reverse">
                    <div class="w-10 h-10 border-2 border-foreground dark:border-dark-foreground bg-accent
                                flex-shrink-0 flex items-center justify-center font-bold">U</div>
                    <div class="bg-foreground text-background dark:bg-dark-primary dark:text-dark-primary-foreground
                                p-5 border-2 border-foreground dark:border-dark-foreground shadow-wb-sm max-w-2xl">
                        <p class="text-sm leading-relaxed font-bold whitespace-pre-wrap">${escapeHtml(msg.content)}</p>
                        <span class="text-[9px] font-mono opacity-70 mt-4 block uppercase tracking-widest">You · ${msg.time}</span>
                    </div>
                </div>`;
        }
        if (msg.role === 'widget') {
            // Workflow interactive widgets are injected as raw HTML messages
            return `<div class="flex gap-4">${msg.html}</div>`;
        }
        return `
            <div class="flex gap-4">
                <div class="w-10 h-10 border-2 border-foreground dark:border-dark-foreground bg-foreground dark:bg-dark-primary
                            text-background dark:text-dark-primary-foreground flex-shrink-0 flex items-center justify-center">
                    <i data-lucide="bot" class="w-5 h-5"></i>
                </div>
                <div class="bg-muted/30 p-5 border-2 border-foreground/10 dark:border-dark-foreground/10 max-w-2xl">
                    <p class="text-sm leading-relaxed whitespace-pre-wrap">${parseMarkdown(msg.content)}</p>
                    <span class="text-[9px] font-mono text-muted-foreground mt-4 block uppercase tracking-widest">
                        ${msg.agent} · ${msg.time}
                    </span>
                </div>
            </div>`;
    }).join('');

    lucide.createIcons();
    const chatMessages = document.getElementById('chat-messages');
    if (chatMessages) chatMessages.scrollTop = chatMessages.scrollHeight;
}

function pushWidgetMessage(agentId, html) {
    chatState.histories[agentId].push({ role: 'widget', html, time: formatTime(new Date()) });
}
