function renderSocialMediaCenter() {
    const container = document.getElementById('main-content');
    if (!container) return;

    const posts = [
        { id: 1, title: 'Epic Tokyo Street Food', platform: 'tiktok', status: 'posted', date: '2h ago', engagement: '1.2k' },
        { id: 2, title: 'LA Sunset Vibes', platform: 'instagram', status: 'failed', date: '5h ago', engagement: '0' },
        { id: 3, title: 'K-Pop Dance Cover', platform: 'youtube', status: 'posted', date: '1d ago', engagement: '8.5k' },
        { id: 4, title: 'Berlin Techno Night', platform: 'tiktok', status: 'posted', date: '1d ago', engagement: '3.4k' },
    ];

    container.innerHTML = `
        <section class="mb-10">
            <h2 class="text-4xl md:text-6xl font-heading font-bold tracking-tighter leading-none">
                Feed <span class="hand-underline">Archive</span>.
            </h2>
            <p class="mt-4 text-muted-foreground text-lg max-w-2xl leading-relaxed">
                Review automated posts and performance metrics across all active regions.
            </p>
        </section>

        <div class="whiteboard-card overflow-hidden">
            <div class="border-b-2 border-foreground dark:border-dark-foreground p-4 bg-muted/20 flex justify-between items-center">
                <h3 class="font-bold uppercase tracking-widest text-sm">Recent Activity</h3>
                <div class="flex gap-2">
                    <div class="badge-wb bg-foreground text-background dark:bg-dark-primary dark:text-dark-primary-foreground">All Platforms</div>
                    <div class="badge-wb">Status: All</div>
                </div>
            </div>
            
            <div class="divide-y-2 divide-foreground/10 dark:divide-dark-foreground/10">
                ${posts.map(post => `
                    <div class="p-6 flex flex-col md:flex-row md:items-center justify-between gap-4 hover:bg-accent/5 transition-colors">
                        <div class="flex items-center gap-4">
                            <div class="w-12 h-12 border-2 border-foreground dark:border-dark-foreground flex items-center justify-center bg-card">
                                <i data-lucide="${post.platform === 'tiktok' ? 'music-2' : post.platform === 'instagram' ? 'instagram' : 'youtube'}" class="w-5 h-5"></i>
                            </div>
                            <div>
                                <div class="font-bold text-lg">${post.title}</div>
                                <div class="text-xs text-muted-foreground flex items-center gap-2">
                                    <span class="uppercase">${post.platform}</span>
                                    <span>•</span>
                                    <span>${post.date}</span>
                                </div>
                            </div>
                        </div>

                        <div class="flex items-center gap-8">
                            <div class="text-center">
                                <div class="text-[10px] uppercase font-black text-muted-foreground mb-1">Engagement</div>
                                <div class="font-mono font-bold text-lg">${post.engagement}</div>
                            </div>
                            <div class="text-center">
                                <div class="text-[10px] uppercase font-black text-muted-foreground mb-1">Status</div>
                                <div class="badge-wb ${post.status === 'posted' ? 'bg-green-500/10 text-green-600 border-green-600' : 'bg-destructive/10 text-destructive border-destructive'}">
                                    ${post.status.toUpperCase()}
                                </div>
                            </div>
                            <button class="btn-wb-outline p-2">
                                <i data-lucide="external-link" class="w-4 h-4"></i>
                            </button>
                        </div>
                    </div>
                `).join('')}
            </div>
            
            <div class="p-4 bg-muted/10 border-t-2 border-foreground dark:border-dark-foreground flex justify-center">
                <button class="text-xs font-bold uppercase tracking-tighter hover:underline">Load more history ↓</button>
            </div>
        </div>

        <section class="mt-12 grid grid-cols-1 md:grid-cols-2 gap-8">
            <div class="whiteboard-card">
                <h3 class="font-bold text-xl mb-4">Top Performing Niche</h3>
                <div class="space-y-4">
                    <div class="relative h-12 border-2 border-foreground dark:border-dark-foreground flex items-center px-4">
                        <div class="absolute inset-0 bg-foreground dark:bg-dark-primary opacity-10" style="width: 85%"></div>
                        <div class="z-10 flex justify-between w-full font-bold text-sm">
                            <span>Anime / Street</span>
                            <span>85%</span>
                        </div>
                    </div>
                    <div class="relative h-12 border-2 border-foreground dark:border-dark-foreground flex items-center px-4">
                        <div class="absolute inset-0 bg-foreground dark:bg-dark-primary opacity-10" style="width: 62%"></div>
                        <div class="z-10 flex justify-between w-full font-bold text-sm">
                            <span>Lifestyle</span>
                            <span>62%</span>
                        </div>
                    </div>
                    <div class="relative h-12 border-2 border-foreground dark:border-dark-foreground flex items-center px-4">
                        <div class="absolute inset-0 bg-foreground dark:bg-dark-primary opacity-10" style="width: 45%"></div>
                        <div class="z-10 flex justify-between w-full font-bold text-sm">
                            <span>Music / Dance</span>
                            <span>45%</span>
                        </div>
                    </div>
                </div>
            </div>

            <div class="whiteboard-card">
                <h3 class="font-bold text-xl mb-4">Storage Usage</h3>
                <div class="flex items-center justify-center py-6">
                    <div class="relative w-32 h-32 border-4 border-foreground dark:border-dark-foreground rounded-full flex items-center justify-center">
                        <div class="text-center">
                            <div class="text-2xl font-bold">42%</div>
                            <div class="text-[8px] uppercase font-black">Filled</div>
                        </div>
                        <svg class="absolute inset-0 w-full h-full -rotate-90">
                            <circle cx="64" cy="64" r="60" fill="none" stroke="currentColor" stroke-width="8" stroke-dasharray="376.8" stroke-dashoffset="218.5" class="text-foreground dark:text-dark-primary opacity-20"></circle>
                        </svg>
                    </div>
                </div>
                <div class="text-center text-xs text-muted-foreground">
                    2.4 GB of 5.0 GB available
                </div>
            </div>
        </section>
    `;

    lucide.createIcons();
}
