// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 21:00 +08:00 harness:Claude
// Runs in the background, also while the app is closed. Separate from the WebUI's own sw.js.
self.addEventListener("install", () => self.skipWaiting());

self.addEventListener("push", event => {
    const alert = event.data.json();
    event.waitUntil(self.registration.showNotification(alert.title, {
        body: alert.body,
        // a newer alert of the same chat replaces the older one, but still rings
        tag: alert.tag,
        renotify: true,
        icon: "/icon-192.png?v=2",
        badge: "/ext-assets/phone_alerts/worker/badge.png",
        data: {path: alert.path},
    }));
});

async function openPath(path) {
    const pages = await clients.matchAll({type: "window", includeUncontrolled: true});
    const page = pages.find(client => client.visibilityState === "visible") ?? pages[0];
    try {
        await page.focus();
        page.postMessage({phoneAlertPath: path});
    } catch {
        // no page is open, or it can't be brought to the front
        await clients.openWindow(path);
    }
}

self.addEventListener("notificationclick", event => {
    event.notification.close();
    event.waitUntil(openPath(event.notification.data.path));
});
