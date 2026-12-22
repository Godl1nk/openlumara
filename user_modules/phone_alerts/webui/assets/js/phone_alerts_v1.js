// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 21:00 +08:00 harness:Claude
(() => {
    const api = "/api/ext/phone_alerts/";
    const workerScope = "/ext-assets/phone_alerts/worker/";
    const workerUrl = workerScope + "alerts_v1.js";
    const deviceKey = "phone_alerts.device";
    const chatLink = /^#chat\/(.+)$/;
    const awayAfterMs = 120000;

    const isApple = /iPhone|iPad|iPod/.test(navigator.userAgent)
        || (navigator.userAgent.includes("Macintosh") && navigator.maxTouchPoints > 1);
    const canPush = "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;

    function deviceName() {
        const agent = navigator.userAgent;
        const system = isApple ? (/iPhone/.test(agent) ? "iPhone" : "iPad")
            : ["Android", "Windows", "Macintosh", "Linux"].find(name => agent.includes(name))?.replace("Macintosh", "Mac") ?? "Device";
        const browser = [["Edg", "Edge"], ["SamsungBrowser", "Samsung"], ["Firefox", "Firefox"], ["Chrome", "Chrome"]]
            .find(([token]) => agent.includes(token))?.[1];
        return browser ? `${system}, ${browser}` : system;
    }

    async function startWorker() {
        const registration = await navigator.serviceWorker.register(workerUrl, {scope: workerScope, updateViaCache: "none"});
        const worker = registration.installing ?? registration.waiting;
        if (!registration.active) {
            await new Promise((resolve, reject) => worker.addEventListener("statechange", () => {
                if (worker.state === "activated") resolve();
                if (worker.state === "redundant") reject(new Error("The background part could not start."));
            }));
        }
        return registration;
    }

    async function findSubscription() {
        const registration = await navigator.serviceWorker.getRegistration(workerScope);
        // without ours, the browser answers with the WebUI's own worker
        return registration?.scope.endsWith(workerScope) ? registration.pushManager.getSubscription() : null;
    }

    async function subscribe(publicKey) {
        const registration = await startWorker();
        await (await registration.pushManager.getSubscription())?.unsubscribe();
        const base64 = publicKey.replace(/-/g, "+").replace(/_/g, "/");
        const subscription = await registration.pushManager.subscribe({
            userVisibleOnly: true,
            applicationServerKey: Uint8Array.from(atob(base64), letter => letter.charCodeAt(0)),
        });
        localStorage.setItem(deviceKey, await simpleApiPost(api + "subscribe", {
            subscription: subscription.toJSON(),
            name: deviceName(),
            previous: localStorage.getItem(deviceKey),
        }));
    }

    document.addEventListener("alpine:init", () => Alpine.store("phoneAlerts", {
        state: "",
        thisDevice: null,
        devices: [],
        options: {},
        busy: false,
        note: "",

        async load() {
            const status = await simpleApiFetch(api + "status");
            this.devices = status.devices;
            this.options = status.options;
            this.thisDevice = localStorage.getItem(deviceKey);
            const isOn = status.devices.some(device => device.id === this.thisDevice);
            if (!canPush) this.state = isApple ? "install" : "unsupported";
            else if (Notification.permission === "denied") this.state = "blocked";
            else this.state = isOn && await findSubscription() ? "on" : "off";
            return status;
        },

        // runs on every page load: keeps a device that was turned on working
        async renew() {
            if (!canPush || !localStorage.getItem(deviceKey) || Notification.permission !== "granted") return;
            const status = await this.load();
            if (this.state === "on") {
                await startWorker();
            } else {
                const subscription = await findSubscription();
                if (subscription) {
                    // still valid here, so it was removed from another device
                    await subscription.unsubscribe();
                    localStorage.removeItem(deviceKey);
                    return;
                }
                await subscribe(status.public_key);
            }
            // the WebUI's own desktop popups would show the same thing twice
            Alpine.store("notifications").send = async () => false;
        },

        async run(work) {
            this.busy = true;
            this.note = "";
            try {
                await work();
            } catch (error) {
                this.note = error?.message ?? String(error);
            }
            this.busy = false;
        },

        turnOn() {
            return this.run(async () => {
                // first, because phones only show the question right after a tap
                const allowed = await Notification.requestPermission() === "granted";
                const status = await this.load();
                if (!allowed) return;
                await subscribe(status.public_key);
                await this.load();
                await this.sendTest();
            });
        },

        remove(device) {
            return this.run(async () => {
                await simpleApiPost(api + "remove", {device});
                if (device === this.thisDevice) {
                    await (await findSubscription())?.unsubscribe();
                    localStorage.removeItem(deviceKey);
                }
                await this.load();
            });
        },

        async sendTest() {
            await simpleApiPost(api + "test", {device: this.thisDevice});
            this.note = "Test sent. It should show up in a few seconds.";
        },

        toggle(name) {
            this.options[name] = !this.options[name];
            return this.run(() => simpleApiPost(api + "options", {[name]: this.options[name]}));
        },
    }));

    // ---- tell the server whether someone is looking, so it doesn't ring for nothing
    let lastInput = Date.now();
    for (const type of ["pointerdown", "pointermove", "touchmove", "wheel", "keydown", "focus"]) {
        addEventListener(type, () => { lastInput = Date.now(); }, {passive: true, capture: true});
    }

    const handleMessage = window.handleWebSocketMessage;
    window.handleWebSocketMessage = data => {
        if (data.type !== "phone_alert_check") return handleMessage(data);
        const isHere = document.visibilityState === "visible" && document.hasFocus() && Date.now() - lastInput < awayAfterMs;
        if (isHere) simpleApiPost(api + "here", {id: data.id}).catch(() => {});
    };

    // ---- open what an alert is about
    async function openLinkedChat() {
        const chatId = location.hash.match(chatLink)?.[1];
        if (!chatId) return;
        history.replaceState(null, "", location.pathname + location.search);
        const ui = Alpine.store("ui");
        if (ui.currentModal) await ui.closeModal();
        if (ui.isMobile) ui.showSidebar = false;
        await Alpine.store("chat").loadChat(decodeURIComponent(chatId));
    }

    async function clearShownAlerts() {
        if (document.visibilityState !== "visible" || !await findSubscription()) return;
        const registration = await navigator.serviceWorker.getRegistration(workerScope);
        for (const shown of await registration.getNotifications()) shown.close();
    }

    document.addEventListener("alpine:initialized", () => {
        const chat = Alpine.store("chat");
        const loadChatList = chat.load;
        chat.load = async function () {
            await loadChatList.call(this);
            await openLinkedChat().catch(() => {});
        };
        addEventListener("hashchange", openLinkedChat);
        if (!canPush) return;

        navigator.serviceWorker.addEventListener("message", event => {
            const path = event.data?.phoneAlertPath;
            if (path) location.hash = new URL(path, location.origin).hash;
        });
        document.addEventListener("visibilitychange", () => clearShownAlerts().catch(() => {}));
        clearShownAlerts().catch(() => {});
        Alpine.store("phoneAlerts").renew().catch(error => console.warn("phone alerts:", error));
    }, {once: true});
})();
