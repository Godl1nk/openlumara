// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 12:45 +08:00 harness:Claude
// Shows the values of an Analyst chart under the mouse, or under a finger that slides over it.
(() => {
    const REACH_PX = 32;
    const DOT_LEAD_PX = 10;  // a point wins from the bar it is drawn on
    const marksOf = new Map();  // plot id -> [[left, top, right, bottom, text]], as parts of the picture
    const openedPictures = new Map();  // the big view of a picture only knows its blob address
    let spot, tip, shownOn, lastEvent;

    const plotId = image =>
        /\/analyst\/plot\?id=([a-f0-9]{32})/.exec(image.dataset.imageToolView || image.src)?.[1] ?? openedPictures.get(image.src);

    const load = async (id, event) => {
        marksOf.set(id, []);
        try {
            marksOf.set(id, await simpleApiFetch(`/api/ext/analyst/marks?id=${id}`));
            if (lastEvent.target === event.target) follow(lastEvent);
        } catch {
            marksOf.delete(id);
        }
    };

    // the picture can be smaller than its element (object-fit: contain)
    const pictureArea = image => {
        const box = image.getBoundingClientRect();
        const scale = Math.min(box.width / image.naturalWidth, box.height / image.naturalHeight);
        const width = image.naturalWidth * scale, height = image.naturalHeight * scale;
        return { left: box.left + (box.width - width) / 2, top: box.top + (box.height - height) / 2, width, height };
    };

    const nearest = (marks, area, x, y) => {
        let found = null, shortest = REACH_PX;
        for (const mark of marks) {
            const [left, top, right, bottom] = mark;
            const across = Math.max(left - x, 0, x - right) * area.width;
            const down = Math.max(top - y, 0, y - bottom) * area.height;
            const distance = Math.hypot(across, down) - (left === right && top === bottom ? DOT_LEAD_PX : 0);
            if (distance <= shortest) [found, shortest] = [mark, distance];
        }
        return found;
    };

    const hide = () => {
        if (!shownOn) return;
        shownOn = null;
        spot.hidden = tip.hidden = true;
    };

    const show = (image, area, [left, top, right, bottom, text]) => {
        if (!tip) {
            [spot, tip] = ["anl-spot", "anl-tip"].map(name => Object.assign(document.createElement("div"), { className: name }));
            document.body.append(spot, tip);
        }
        shownOn = image;
        spot.hidden = tip.hidden = false;
        const isDot = left === right && top === bottom;
        spot.classList.toggle("is-dot", isDot);
        const x = area.left + left * area.width, y = area.top + top * area.height;
        const width = (right - left) * area.width, height = (bottom - top) * area.height;
        spot.style.cssText = `left:${x}px;top:${y}px;width:${width}px;height:${height}px`;
        tip.textContent = text;
        const { offsetWidth, offsetHeight } = tip;
        const middle = x + width / 2 - offsetWidth / 2;
        const above = y - offsetHeight - 12;
        tip.style.left = Math.max(8, Math.min(innerWidth - offsetWidth - 8, middle)) + "px";
        tip.style.top = (above < 8 ? y + (isDot ? 14 : Math.min(height, 40) + 8) : above) + "px";
    };

    const follow = event => {
        lastEvent = event;
        const image = event.target;
        const id = image.tagName === "IMG" && image.naturalWidth && plotId(image);
        if (!id) return hide();
        if (!marksOf.has(id)) return load(id, event);
        const area = pictureArea(image);
        const mark = nearest(marksOf.get(id), area, (event.clientX - area.left) / area.width, (event.clientY - area.top) / area.height);
        mark ? show(image, area, mark) : hide();
    };

    document.addEventListener("pointermove", follow, { passive: true });
    document.addEventListener("pointerdown", follow, { passive: true });
    document.addEventListener("scroll", hide, { passive: true, capture: true });
    document.addEventListener("click", event => {
        const image = event.target;
        const id = image.tagName === "IMG" && plotId(image);
        if (id) openedPictures.set(image.src, id);
        hide();
    }, true);
})();
