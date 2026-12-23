// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 22:30 +08:00 harness:Claude
/*
 * Safari before 27 doesn't hold your place when something above it changes size, so the chat
 * jumped whenever older turns were loaded, unloaded or filled in.
 * this puts it back before the change is painted, like other browsers do by themselves.
 * newer iPhones and iPads use it too (ios_scroll.css turns theirs off), so they all behave the same
 */
document.addEventListener('alpine:initialized', () => {
    const messages = document.getElementById('messages');
    if (!messages || Alpine.store('ui').browserHoldsPlace) return;

    let turns = [];
    let place = null;
    let placeTop = 0;
    let scrolledTo = 0;
    let turnsChangedAt = -Infinity;

    // scrolling doesn't change this, only something above the turn does
    const topInChat = turn => turn.getBoundingClientRect().top + messages.scrollTop;

    const holdPlace = () => {
        const moved = place?.isConnected ? topInChat(place) - placeTop : 0;
        if (Math.abs(moved) >= 1) {
            // at the end the browser has already moved the page itself
            const atEnd = messages.scrollHeight - messages.clientHeight - messages.scrollTop <= 1;
            messages.scrollTo({ top: (atEnd ? scrolledTo : messages.scrollTop) + moved, behavior: 'instant' });
        }

        // loaded turns fill in a moment later, hold on to the old one until then
        if (!place?.isConnected || performance.now() - turnsChangedAt > 300) {
            const viewTop = messages.getBoundingClientRect().top;
            // questions get pinned to the top, replies stay where they are
            place = turns.find(turn => turn.getBoundingClientRect().bottom > viewTop
                && !turn.querySelector(':scope > .message-wrapper.user'));
        }
        placeTop = place ? topInChat(place) : 0;
        scrolledTo = messages.scrollTop;
    };

    const sizes = new ResizeObserver(holdPlace);
    const observeTurns = () => {
        turns = [...messages.querySelectorAll('.turn')];
        [...turns, ...messages.querySelectorAll('.older-turns')].forEach(turn => sizes.observe(turn));
    };

    new MutationObserver(() => {
        turnsChangedAt = performance.now();
        observeTurns();
        holdPlace();
    }).observe(messages, { childList: true });
    messages.addEventListener('scroll', holdPlace, { passive: true });
    observeTurns();
});
