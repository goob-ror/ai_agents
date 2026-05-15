function renderAccountsCenter() {
    const container = document.getElementById('main-content');
    if (!container) return;

    const accounts = [
        { id: 1, platform: 'tiktok', username: '@tokyo_scout', status: 'connected', followers: '12.4k' },
        { id: 2, platform: 'instagram', username: 'la_hype_official', status: 'connected', followers: '45.2k' },
        { id: 3, platform: 'youtube', username: 'Mumbai Reels Channel', status: 'disconnected', followers: '2.1k' },
    ];

    const platformIcons = {
        tiktok: 'music-2',
        instagram: 'instagram',
        youtube: 'youtube'
    };

    container.innerHTML = `
        <section class="mb-10">
            <h2 class="text-4xl md:text-6xl font-heading font-bold tracking-tighter leading-none">
                Your <span class="hand-underline">Command Center</span>.
            </h2>
            <p class="mt-4 text-muted-foreground text-lg max-w-2xl leading-relaxed">
                Link and manage your social identities across platforms. Securely stored and ready for automation.
            </p>
        </section>

        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            ${accounts.map(account => `
                <div class="whiteboard-card flex flex-col">
                    <div class="flex items-center justify-between mb-6">
                        <div class="w-12 h-12 border-2 border-foreground dark:border-dark-foreground flex items-center justify-center bg-accent/20">
                            <i data-lucide="${platformIcons[account.platform]}" class="w-6 h-6"></i>
                        </div>
                        <div class="badge-wb ${account.status === 'connected' ? 'bg-green-500/10 text-green-600 border-green-600' : 'bg-destructive/10 text-destructive border-destructive'}">
                            ${account.status}
                        </div>
                    </div>
                    
                    <div class="mb-6">
                        <h3 class="font-bold text-xl mb-1">${account.username}</h3>
                        <p class="text-xs text-muted-foreground uppercase font-mono">${account.platform} account</p>
                    </div>

                    <div class="grid grid-cols-2 gap-4 mb-6">
                        <div class="whiteboard-card-sm py-2">
                            <div class="text-[9px] uppercase font-black text-muted-foreground">Followers</div>
                            <div class="text-lg font-bold">${account.followers}</div>
                        </div>
                        <div class="whiteboard-card-sm py-2">
                            <div class="text-[9px] uppercase font-black text-muted-foreground">Reach</div>
                            <div class="text-lg font-bold">98%</div>
                        </div>
                    </div>

                    <div class="mt-auto flex gap-2">
                        <button class="btn-wb-outline flex-1 text-xs py-2">
                            <i data-lucide="settings" class="w-3 h-3 mr-2"></i> Config
                        </button>
                        <button class="btn-wb-primary flex-1 text-xs py-2">
                            <i data-lucide="refresh-cw" class="w-3 h-3 mr-2"></i> Sync
                        </button>
                    </div>
                </div>
            `).join('')}

            <!-- Add Account Placeholder -->
            <button class="min-h-[320px] border-2 border-dashed border-foreground/40 dark:border-dark-foreground/40 hover:border-foreground dark:hover:border-dark-foreground hover:bg-accent/50 transition-all flex flex-col items-center justify-center gap-3 group">
                <div class="w-12 h-12 border-2 border-foreground dark:border-dark-foreground flex items-center justify-center group-hover:bg-foreground dark:group-hover:bg-dark-primary group-hover:text-background dark:group-hover:text-dark-primary-foreground transition-colors">
                    <i data-lucide="plus" class="w-6 h-6"></i>
                </div>
                <span class="font-bold text-lg">Add Social Account</span>
                <p class="text-xs text-muted-foreground max-w-[200px] text-center">TikTok, Instagram, or YouTube Shorts</p>
            </button>
        </div>
    `;

    lucide.createIcons();
}
