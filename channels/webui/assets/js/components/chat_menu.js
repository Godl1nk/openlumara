// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 10:48 +08:00 harness:Claude
// the phone's way to what a pc has in its sidebar and behind Ctrl+K
function chatMenu() {
    return {
        open: false,
        items: [
            { label: 'New chat', icon: 'add', run: () => Alpine.store('chat').newChat() },
            {
                label: 'Rename chat', icon: 'edit', needsChat: true,
                run: () => {
                    const chat = Alpine.store('chat');
                    const title = prompt('Chat name:', chat.chat?.title ?? '')?.trim();
                    if (title) return chat.renameChat(chat.selectedChat, title);
                }
            },
            { label: 'Export chat', icon: 'download', needsChat: true, run: () => Alpine.store('chat').export() },
            { label: 'Search chats', icon: 'search', run: () => Alpine.store('ui').openModal('global_search') },
            { label: 'All commands', icon: 'sparkle', run: () => Alpine.store('palette').open() }
        ]
    };
}
