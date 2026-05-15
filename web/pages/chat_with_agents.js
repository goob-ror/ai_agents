// ── Chat with Agents ──────────────────────────────────────────────────────────
// Components loaded before this file (see index.html):
//   components/chat.state.js    — shared state & AGENTS config
//   components/chat.helpers.js  — utilities (escapeHtml, formatTime, etc.)
//   components/chat.api.js      — all fetch/API calls
//   components/chat.messages.js — message + sidebar rendering
//   components/chat.workflow.js — workflow state machine

function renderChatWithAgents() {
    const container = document.getElementById('main-content');
    if (!container) return;

    if (!chatState.activeAgent) {
        chatState.activeAgent = AGENTS[0].id;
        AGENTS.forEach(a => { if (!chatState.histories[a.id]) chatState.histories[a.id] = []; });
    }

    const activeAgent = AGENTS.find(a => a.id === chatState.activeAgent);

    container.innerHTML = `
        <div class="flex h-full w-full border-t-2 border-foreground dark:border-dark-foreground overflow-hidden">

            <!-- Sidebar -->
            <aside class="w-80 border-r-2 border-foreground dark:border-dark-foreground bg-muted/10 flex flex-col h-full">
                <div class="p-4 border-b-2 border-foreground/10 dark:border-dark-foreground/10">
                    <h3 class="font-heading font-bold text-lg tracking-tight uppercase">Agents</h3>
                    <p class="text-[10px] text-muted-foreground font-mono">Select a persona to chat with</p>
                </div>
                <div class="flex-1 overflow-y-auto p-2 space-y-2" id="agent-list">
                    ${AGENTS.map(a => renderAgentButton(a)).join('')}
                </div>
                <div class="p-4 border-t-2 border-foreground/10 dark:border-dark-foreground/10 bg-accent/5 space-y-2">
                    <button onclick="clearChatHistory()"
                        class="btn-wb-outline w-full text-[10px] py-1 font-black uppercase">
                        <i data-lucide="trash-2" class="w-3 h-3 mr-1"></i> Clear History
                    </button>
                    <button onclick="resetWorkflow()"
                        class="btn-wb-outline w-full text-[10px] py-1 font-black uppercase">
                        <i data-lucide="refresh-cw" class="w-3 h-3 mr-1"></i> Reset Workflow
                    </button>
                </div>
            </aside>

            <!-- Chat area -->
            <section class="flex-1 flex flex-col h-full bg-card dark:bg-dark-background relative">

                <!-- Header -->
                <div class="h-14 border-b-2 border-foreground dark:border-dark-foreground flex items-center
                            justify-between px-6 bg-background/50 dark:bg-dark-card/50 backdrop-blur-sm z-10">
                    <div class="flex items-center gap-3">
                        <div class="w-6 h-6 bg-foreground dark:bg-dark-primary text-background dark:text-dark-primary-foreground
                                    flex items-center justify-center">
                            <i data-lucide="bot" class="w-4 h-4"></i>
                        </div>
                        <span class="font-bold text-sm">
                            Chatting with <span class="hand-underline">${activeAgent?.name}</span>
                        </span>
                    </div>
                    <div id="chat-status-bar" class="flex gap-4">
                        <div class="flex items-center gap-1 text-[10px] font-mono text-muted-foreground">
                            <span class="w-2 h-2 bg-green-500 rounded-full animate-pulse"></span>READY
                        </div>
                    </div>
                </div>

                <!-- Messages -->
                <div class="flex-1 overflow-y-auto p-8" id="chat-messages">
                    <div class="max-w-3xl mx-auto space-y-8" id="messages-inner"></div>
                </div>

                <!-- Input -->
                <div class="p-6 border-t-2 border-foreground dark:border-dark-foreground bg-background">
                    <div class="max-w-3xl mx-auto">
                        <div class="relative flex items-end gap-2">
                            <textarea id="chat-input"
                                placeholder="Chat freely, or say 'scout anime trends' to start the workflow…"
                                rows="1"
                                class="w-full bg-card dark:bg-dark-card border-2 border-foreground dark:border-dark-foreground
                                       p-4 text-sm font-bold focus:outline-none placeholder:font-normal shadow-wb
                                       transition-all focus:-translate-x-0.5 focus:-translate-y-0.5
                                       focus:shadow-[6px_6px_0_0_oklch(0.12_0_0)] resize-none"
                                onkeydown="handleChatKeydown(event)"></textarea>
                            <button onclick="sendChatMessage()" class="btn-wb-primary p-3 flex-shrink-0">
                                <i data-lucide="send" class="w-5 h-5"></i>
                            </button>
                        </div>
                        <p class="mt-3 text-[9px] text-muted-foreground font-mono text-center uppercase tracking-widest">
                            Enter to send · Shift+Enter for new line · Say "scout [topic]" to start workflow
                        </p>
                    </div>
                </div>
            </section>
        </div>`;

    renderChatMessages();
    lucide.createIcons();
}

function switchAgent(agentId) {
    chatState.activeAgent = agentId;
    renderChatWithAgents();
}

function clearChatHistory() {
    chatState.histories[chatState.activeAgent] = [];
    renderChatMessages();
    refreshAgentList();
}

function resetWorkflow() {
    chatState.workflow[chatState.activeAgent] = null;
    getWorkflow(chatState.activeAgent);
    refreshAgentList();
    pushAssistantMessage(chatState.activeAgent, 'Workflow reset. Ready to scout a new topic.');
    renderChatMessages();
}

function handleChatKeydown(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();
        sendChatMessage();
    }
}

async function sendChatMessage() {
    const input = document.getElementById('chat-input');
    const message = input?.value.trim();
    if (!message) return;

    const agentId = chatState.activeAgent;
    input.value = '';
    input.style.height = 'auto';

    pushUserMessage(agentId, message);
    renderChatMessages();
    refreshAgentList();

    // Detect workflow scout intent
    if (detectWorkflowIntent(message)) {
        const keyword = extractKeyword(message);
        await workflowScout(agentId, keyword);
        return;
    }

    // Regular freeform chat
    statusThinking();
    appendTypingIndicator();

    try {
        const reply = await apiChat(agentId, message);
        removeTypingIndicator();
        pushAssistantMessage(agentId, reply);
    } catch (err) {
        removeTypingIndicator();
        pushAssistantMessage(agentId, `Error: ${err.message}`);
    }

    renderChatMessages();
    refreshAgentList();
    statusReady();
}
