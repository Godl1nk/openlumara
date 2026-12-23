// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 10:48 +08:00 harness:Claude
/*
 * what a refresh or a switch to another chat should not lose: the open chat and
 * the unsent text. also puts the chat name and finished replies in the browser tab
 */
const LAST_CHAT_KEY = 'chat.last_chat';
const DRAFT_KEY = 'chat.draft.';
const DRAFT_PAUSE_MS = 400;

// drafts written while this was still the chat_extras module
for (const key of Object.keys(localStorage).filter(key => key.startsWith('chat_extras.'))) {
    localStorage.setItem(key.replace('chat_extras.', 'chat.'), localStorage.getItem(key));
    localStorage.removeItem(key);
}

function keepInStorage(storage, key, value) {
    try {
        if (value) storage.setItem(key, value);
        else storage.removeItem(key);
    } catch (error) {
        console.warn('could not save', key, error);
    }
}

function keepDrafts(chat) {
    let openChat = chat.selectedChat;
    let unsaved = null;
    let saveTimer = null;

    function save() {
        clearTimeout(saveTimer);
        if (unsaved) keepInStorage(localStorage, DRAFT_KEY + (unsaved.chatId ?? ''), unsaved.text);
        unsaved = null;
    }

    function show(draft) {
        chat.user_input = draft ?? '';
        // the box only resizes itself while typing; wait for the multi-line layout to settle first
        requestAnimationFrame(() => requestAnimationFrame(() =>
            document.getElementById('user-input')?.dispatchEvent(new Event('autosize'))));
    }

    if (!chat.user_input) show(localStorage.getItem(DRAFT_KEY + (openChat ?? '')));

    Alpine.effect(() => {
        const chatId = chat.selectedChat;
        const text = chat.user_input;

        if (chatId !== openChat) {
            save();
            const cameFromHome = !openChat;
            const draft = localStorage.getItem(DRAFT_KEY + (chatId ?? ''));
            openChat = chatId;
            if (!cameFromHome || draft) {
                show(draft);
                return;
            }
            // text typed before any chat was open belongs to the chat it opens
            localStorage.removeItem(DRAFT_KEY);
        }

        unsaved = { chatId, text };
        clearTimeout(saveTimer);
        saveTimer = setTimeout(save, DRAFT_PAUSE_MS);
    });

    for (const leaving of ['pagehide', 'visibilitychange']) window.addEventListener(leaving, save);
    window.addEventListener('chat-deleted', ({ detail }) => {
        if (unsaved?.chatId === detail.id) unsaved = null;
        localStorage.removeItem(DRAFT_KEY + detail.id);
    });
}

function nameBrowserTab(chat, stream) {
    const siteName = document.title;
    const away = Alpine.reactive({ finishedReplies: 0 });
    let streaming = [];

    Alpine.effect(() => {
        const nowStreaming = [...stream.streamingChatIds];
        const finished = streaming.filter(chatId => !nowStreaming.includes(chatId)).length;
        streaming = nowStreaming;
        if (finished && !document.hasFocus()) away.finishedReplies += finished;
    });

    Alpine.effect(() => {
        const chatName = chat.selectedChat && chat.headerTitle();
        const count = away.finishedReplies ? `(${away.finishedReplies}) ` : '';
        document.title = count + (chatName ? `${chatName} · ${siteName}` : siteName);
    });

    window.addEventListener('focus', () => { away.finishedReplies = 0; });
}

// call once, after the chat list has loaded
async function resumeChatSession(chat, stream) {
    // a browser tab keeps its own chat; the installed app also finds it again after being closed
    const storage = window.matchMedia('(display-mode: standalone)').matches ? localStorage : sessionStorage;
    const lastChat = storage.getItem(LAST_CHAT_KEY);

    // selects the chat before its first await, so everything below already starts on it.
    // fails when it was deleted meanwhile: the start page stays
    const reopening = lastChat && !chat.selectedChat && chat.loadChat(lastChat).catch(() => {});
    Alpine.effect(() => keepInStorage(storage, LAST_CHAT_KEY, chat.selectedChat));
    keepDrafts(chat);
    nameBrowserTab(chat, stream);
    await reopening;
}
