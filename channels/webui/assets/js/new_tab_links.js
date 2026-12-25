// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 14:26 +08:00 harness:Claude
// links that lead out of the app open in a new tab, so the chat stays where it is
document.addEventListener('click', (event) => {
    const link = event.target.closest?.('a[href]');
    if (!link || link.target || link.hasAttribute('download') || !/^https?:$/.test(link.protocol)) return;

    // #documents and #pi are pages inside the app
    const staysHere = link.origin + link.pathname + link.search === location.origin + location.pathname + location.search;
    if (staysHere) return;

    link.target = '_blank';
    link.rel = 'noopener noreferrer';
}, true);
