// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 20:00 +08:00 harness:Claude
(() => {
    const lastChatKey = "chat_extras.last_chat";
    const draftKey = chatId => "chat_extras.draft." + (chatId ?? "");
    // a browser tab keeps its own chat across a refresh; the installed app also keeps it after being closed
    const lastChatStorage = matchMedia("(display-mode: standalone)").matches ? localStorage : sessionStorage;

    function store(storage, key, value) {
        if (value) storage.setItem(key, value);
        else storage.removeItem(key);
    }

    function keepDrafts(chat) {
        let openChat = chat.selectedChat;

        function showDraft(draft) {
            chat.user_input = draft ?? "";
            // the box only resizes itself while typing; wait for the multi-line layout to settle first
            requestAnimationFrame(() => requestAnimationFrame(() =>
                document.getElementById("user-input")?.dispatchEvent(new Event("autosize"))));
        }

        if (!chat.user_input) showDraft(localStorage.getItem(draftKey(openChat)));

        Alpine.effect(() => {
            const chatId = chat.selectedChat;
            const text = chat.user_input;
            if (chatId !== openChat) {
                const cameFromHome = !openChat;
                const draft = localStorage.getItem(draftKey(chatId));
                openChat = chatId;
                if (cameFromHome && !draft) {
                    // text typed before any chat was open belongs to the chat it opens
                    localStorage.removeItem(draftKey());
                } else {
                    showDraft(draft);
                    return;
                }
            }
            store(localStorage, draftKey(chatId), text);
        });

        addEventListener("chat-deleted", event => localStorage.removeItem(draftKey(event.detail.id)));
    }

    function nameTab(chat, stream) {
        const siteName = document.title;
        const tab = Alpine.reactive({finishedWhileAway: 0});
        let streaming = [];

        Alpine.effect(() => {
            const nowStreaming = [...(stream.streamingChatIds ?? [])];
            const finished = streaming.filter(chatId => !nowStreaming.includes(chatId));
            streaming = nowStreaming;
            if (!finished.length) return;

            if (!document.hasFocus()) tab.finishedWhileAway += finished.length;
            for (const chatId of finished) {
                simpleApiPost("/api/ext/chat_extras/name_chat", {chat_id: chatId}).catch(() => {});
            }
        });

        Alpine.effect(() => {
            const chatName = chat.selectedChat && chat.headerTitle();
            const finished = tab.finishedWhileAway ? `(${tab.finishedWhileAway}) ` : "";
            document.title = finished + (chatName ? `${chatName} · ${siteName}` : siteName);
        });

        addEventListener("focus", () => { tab.finishedWhileAway = 0; });
    }

    document.addEventListener("alpine:init", () => Alpine.data("chatMenu", () => ({
        open: false,
        items: [
            {label: "New chat", icon: "add", run: () => Alpine.store("chat").newChat()},
            {label: "Rename chat", icon: "edit", needsChat: true, run: () => {
                const chat = Alpine.store("chat");
                const title = prompt("Chat name:", chat.chat?.title ?? "")?.trim();
                if (title) return chat.renameChat(chat.selectedChat, title);
            }},
            {label: "Export chat", icon: "download", needsChat: true, run: () => Alpine.store("chat").export()},
            {label: "Search chats", icon: "search", run: () => Alpine.store("ui").openModal("global_search")},
            {label: "All commands", icon: "sparkle", run: () => Alpine.store("palette").open()},
        ],
    })));

    document.addEventListener("alpine:initialized", () => {
        const chat = Alpine.store("chat");
        const loadChatList = chat.load;

        chat.load = async function () {
            const lastChat = lastChatStorage.getItem(lastChatKey);
            try {
                await loadChatList.call(this);
            } finally {
                // selects the chat right away, so everything below already starts on it.
                // if it was deleted meanwhile, this fails and the start page stays
                const reopening = lastChat && !this.selectedChat && this.loadChat(lastChat).catch(() => {});
                Alpine.effect(() => store(lastChatStorage, lastChatKey, chat.selectedChat));
                keepDrafts(chat);
                nameTab(chat, Alpine.store("stream"));
                await reopening;
            }
        };
    }, {once: true});
})();
