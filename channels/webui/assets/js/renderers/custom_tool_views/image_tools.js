// -- AI GENERATED CODE (GPT-6) :: 2026-11-21 17:42:04 +08:00 harness:Codex
// image generation/editing tool cards. markup lives in chat/tool_displays.html,
// styling in chat/custom_tool_views.css.
// -- AI GENERATED CODE (GPT-6.2-Sol) :: 2026-11-23 21:06 +08:00 harness:Codex
const IMAGE_TOOL_VIEW_PATHS = ['/api/ext/stable_diffusion/view', '/api/ext/image_tools/view', '/api/ext/analyst/plot'];
const IMAGE_TOOL_VIEW_SELECTOR = IMAGE_TOOL_VIEW_PATHS.map(path => `img[src*="${path}"]`).join(',');

function isImageToolView(url) {
    if (!url) return false;
    try {
        const parsed = new URL(url, window.location.href);
        return parsed.origin === window.location.origin && IMAGE_TOOL_VIEW_PATHS.includes(parsed.pathname);
    } catch {
        return false;
    }
}

// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 23:40 +08:00 harness:Claude
// a finished reply is drawn anew: its pictures stay for a moment, so they are there right away
const IMAGE_FILE_KEEP_MS = 10000;
const _imageToolFiles = new Map();  // url -> { objectUrl, ready, users, timer }

async function fetchImageToolFile(url) {
    const response = await fetch(url, { redirect: 'error' });
    if (!response.ok || !response.headers.get('content-type')?.startsWith('image/')) return null;
    return URL.createObjectURL(await response.blob());
}

function borrowImageToolFile(url) {
    let file = _imageToolFiles.get(url);
    if (!file) {
        file = { users: 0 };
        file.ready = fetchImageToolFile(url).catch(() => null).then(objectUrl => {
            file.objectUrl = objectUrl;
            // the next one to ask tries again
            if (!objectUrl) _imageToolFiles.delete(url);
        });
        _imageToolFiles.set(url, file);
    }
    file.users++;
    clearTimeout(file.timer);
    return file;
}

function returnImageToolFile(url, file) {
    if (--file.users) return;
    file.timer = setTimeout(async () => {
        _imageToolFiles.delete(url);
        if (await file.ready) URL.revokeObjectURL(file.objectUrl);
    }, IMAGE_FILE_KEEP_MS);
}

function bindImageToolFile(element, attribute, url, download = null) {
    let file;
    let observer;
    let released = false;
    element.removeAttribute(attribute);
    download?.removeAttribute('href');

    const show = () => {
        if (released || !file.objectUrl) return;
        element.setAttribute(attribute, file.objectUrl);
        download?.setAttribute('href', file.objectUrl);
    };
    const load = () => {
        file = borrowImageToolFile(url);
        show();
        if (!file.objectUrl) file.ready.then(show);
    };

    if (element.loading === 'lazy' && !_imageToolFiles.has(url)) {
        observer = new IntersectionObserver(entries => {
            if (!entries.some(entry => entry.isIntersecting)) return;
            observer.disconnect();
            load();
        // two screens ahead, so nothing you are looking at moves when it gets its height
        }, { root: element.closest('#messages'), rootMargin: '200% 0px' });
        observer.observe(element);
    } else {
        load();
    }

    return () => {
        released = true;
        observer?.disconnect();
        if (file) returnImageToolFile(url, file);
    };
}

document.addEventListener('alpine:init', () => {
    Alpine.directive('image-tool-file', (element, { expression, value }, { evaluateLater, effect, cleanup }) => {
        const viewer = value === 'viewer';
        const target = viewer ? element.querySelector('img') : element;
        const download = viewer ? element.querySelector('a.download') : null;
        const attribute = viewer ? 'src' : value || 'src';
        const getUrl = evaluateLater(expression);
        let release;
        effect(() => getUrl(url => {
            release?.();
            if (isImageToolView(url)) {
                release = bindImageToolFile(target, attribute, url, download);
            } else {
                release = undefined;
                target.removeAttribute(attribute);
                download?.removeAttribute('href');
            }
        }));
        cleanup(() => release?.());
    });
    registerToolDisplay({
        match: /^(?:image_tools|stable_diffusion)_(generate|resize|crop|rotate|flip|apply_filter|add_text|convert_format)$/,
        view: 'image-result',
        summary: res => res?.content?.filename || ''
    });
});

const IMAGE_TOOL_ACTION = /^(tools_)?(generate|resize|crop|rotate|flip|apply_filter|add_text|convert_format)$/;

// steps start expanded when they contain an image so the picture is visible
function stepHasImageResult(step) {
    for (const group of (step?.modules ?? [])) {
        if (!['image', 'image_tools', 'stable_diffusion'].includes(String(group?.module || '').toLowerCase())) continue;
        for (const action of (group?.actions ?? [])) {
            if (IMAGE_TOOL_ACTION.test(action?.name || '')) return true;
        }
    }
    return false;
}

function turnHasImageResult(turn) {
    if ((turn?.steps ?? []).some(stepHasImageResult)) return true;
    for (const segment of (turn?.messages ?? [])) {
        for (const tool of (segment?.tool_calls ?? [])) {
            if (toolDisplayView(tool) === 'image-result') return true;
        }
    }
    return false;
}
