function currentChatId() {
    try {
        return Alpine.store('chat').selectedChat || null;
    } catch (e) {
        return null;
    }
}

async function simpleApiFetch(url, signal = null) {
    // unwraps the {success, data} envelope; throws data on failure
    const chatId = currentChatId();
    if (chatId && !/[?&]chat_id=/.test(url)) {
        url += (url.includes('?') ? '&' : '?') + 'chat_id=' + encodeURIComponent(chatId);
    }
    const raw_data = await(
        await fetch(url, signal ? { signal } : {})
    ).json()

    if (!raw_data.success) {
        throw raw_data.data;
    }

    return raw_data.data;
}
async function simpleApiPost(url, content=null) {
    // unwraps the {success, data} envelope; throws data on failure
    const chatId = currentChatId();
    if (chatId && content && typeof content === 'object' && !Array.isArray(content) && content.chat_id === undefined) {
        content = { ...content, chat_id: chatId };
    }
    if (chatId && content?.chat_id === undefined && !/[?&]chat_id=/.test(url)) {
        url += (url.includes('?') ? '&' : '?') + 'chat_id=' + encodeURIComponent(chatId);
    }
    const raw_data = await(
        await fetch(url, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(content)
        })
    ).json()

    if (!raw_data.success) {
        throw raw_data.data;
    }

    return raw_data.data;
}

async function simpleSocketSend(data) {
    // every command names its chat explicitly (mirrors what the HTTP
    // helpers do): inject the chat this tab is viewing unless the caller
    // already set one. commands that ignore chat_id simply ignore the field
    let payload = data;
    if (data && typeof data === 'object' && !Array.isArray(data) && data.chat_id === undefined) {
        const chatId = currentChatId();
        if (chatId) payload = { ...data, chat_id: chatId };
    }

    if (!window.socket || window.socket.readyState !== WebSocket.OPEN) {
        return false;
    }

    try {
        window.socket.send(JSON.stringify(payload));
        return true;
    } catch (e) {
        return false;
    }
}

// -- AI GENERATED CODE (GPT-6.2-Sol) :: 2026-12-08 08:04 +08:00 harness:Codex
async function logoutWebUI() {
    if (!window.confirm('Log out?')) return;
    try {
        const response = await fetch('/logout', { method: 'POST', headers: { 'X-OpenLumara': '1' } });
        if (!response.ok) throw new Error('Logout request failed');
        window.location.assign('/login');
    } catch {
        await Alpine.store('ui').toast('Could not log out. Please try again.');
    }
}
