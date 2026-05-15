// ── Utility helpers ───────────────────────────────────────────────────────────

function formatTime(date) {
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function escapeHtml(str) {
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
}

function parseMarkdown(str) {
    return escapeHtml(str)
        .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.+?)\*/g,     '<em>$1</em>')
        .replace(/`(.+?)`/g,       '<code>$1</code>');
}

function setStatusBar(html) {
    const el = document.getElementById('chat-status-bar');
    if (el) el.innerHTML = html;
}

function statusReady() {
    setStatusBar(`
        <div class="flex items-center gap-1 text-[10px] font-mono text-muted-foreground">
            <span class="w-2 h-2 bg-green-500 rounded-full animate-pulse"></span>READY
        </div>`);
}

function statusThinking(label = 'THINKING...') {
    setStatusBar(`
        <div class="flex items-center gap-1 text-[10px] font-mono text-muted-foreground">
            <span class="w-2 h-2 bg-yellow-400 rounded-full animate-pulse"></span>${label}
        </div>`);
}

function appendTypingIndicator() {
    const inner = document.getElementById('messages-inner');
    if (!inner) return;
    const div = document.createElement('div');
    div.id = 'typing-indicator';
    div.className = 'flex gap-4';
    div.innerHTML = `
        <div class="w-10 h-10 border-2 border-foreground dark:border-dark-foreground bg-foreground dark:bg-dark-primary
                    text-background dark:text-dark-primary-foreground flex-shrink-0 flex items-center justify-center">
            <i data-lucide="bot" class="w-5 h-5"></i>
        </div>
        <div class="bg-muted/30 p-5 border-2 border-foreground/10 dark:border-dark-foreground/10 flex items-center gap-2">
            <span class="w-2 h-2 bg-foreground dark:bg-dark-foreground rounded-full animate-bounce" style="animation-delay:0ms"></span>
            <span class="w-2 h-2 bg-foreground dark:bg-dark-foreground rounded-full animate-bounce" style="animation-delay:150ms"></span>
            <span class="w-2 h-2 bg-foreground dark:bg-dark-foreground rounded-full animate-bounce" style="animation-delay:300ms"></span>
        </div>`;
    inner.appendChild(div);
    lucide.createIcons();
    const msgs = document.getElementById('chat-messages');
    if (msgs) msgs.scrollTop = msgs.scrollHeight;
}

function removeTypingIndicator() {
    const el = document.getElementById('typing-indicator');
    if (el) el.remove();
}

function pushAssistantMessage(agentId, content) {
    const agent = AGENTS.find(a => a.id === agentId);
    chatState.histories[agentId].push({
        role: 'assistant',
        content,
        agent: agent?.name || agentId,
        time: formatTime(new Date()),
    });
}

function pushUserMessage(agentId, content) {
    chatState.histories[agentId].push({
        role: 'user',
        content,
        time: formatTime(new Date()),
    });
}
