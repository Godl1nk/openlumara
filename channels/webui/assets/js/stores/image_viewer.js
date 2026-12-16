// -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-16 15:28 +08:00 harness:Antigravity
const IMAGE_VIEWER_STORE = {
    open: false,
    items: [],
    index: 0,
    zoomed: false,
    _bound: false,

    init() {
        if (this._bound) return;
        this._bound = true;

        document.addEventListener('click', event => {
            const img = event.target?.closest?.('#messages img');
            if (!img) return;
            // Skip Pi Coder's own inline lightbox thumbnails and tiny UI/icon images
            if (img.closest('.pi-inline-term, .pi-img-thumb, button, .tool-header')) return;
            const src = img.currentSrc || img.getAttribute('src') || '';
            if (!src) return;
            const rect = img.getBoundingClientRect();
            if (rect.width > 0 && rect.width < 36 && rect.height > 0 && rect.height < 36) return;

            event.preventDefault();
            event.stopPropagation();
            this.openFromElement(img);
        });
    },

    _collectChatImages() {
        const container = document.getElementById('messages');
        if (!container) return [];
        const nodes = Array.from(container.querySelectorAll('img')).filter(el => {
            if (el.closest('.pi-inline-term, .pi-img-thumb, button, .tool-header')) return false;
            const src = el.currentSrc || el.getAttribute('src') || '';
            if (!src) return false;
            const rect = el.getBoundingClientRect();
            return !(rect.width > 0 && rect.width < 36 && rect.height > 0 && rect.height < 36);
        });
        return nodes.map(el => ({
            el,
            src: el.currentSrc || el.getAttribute('src') || '',
            alt: el.getAttribute('alt') || '',
            sdToken: el.getAttribute('data-img') || '',
        }));
    },

    openFromElement(imgEl) {
        const collected = this._collectChatImages();
        let targetIdx = collected.findIndex(item => item.el === imgEl);
        if (targetIdx === -1) {
            collected.push({
                el: imgEl,
                src: imgEl.currentSrc || imgEl.getAttribute('src') || '',
                alt: imgEl.getAttribute('alt') || '',
                sdToken: imgEl.getAttribute('data-img') || '',
            });
            targetIdx = collected.length - 1;
        }
        this.items = collected.map(({ src, alt, sdToken }) => ({ src, alt, sdToken }));
        this.index = targetIdx;
        this.zoomed = false;
        this.open = true;
    },

    current() {
        return this.items[this.index] || null;
    },

    caption() {
        const item = this.current();
        if (!item) return '';
        if (item.alt && !item.alt.startsWith('data:')) return item.alt;
        if (item.src && !item.src.startsWith('data:')) {
            try {
                const path = new URL(item.src, window.location.origin).pathname;
                return decodeURIComponent(path.split('/').pop() || 'Image');
            } catch (_) {}
        }
        return 'Image';
    },

    prev() {
        if (this.items.length < 2) return;
        this.index = (this.index - 1 + this.items.length) % this.items.length;
        this.zoomed = false;
    },

    next() {
        if (this.items.length < 2) return;
        this.index = (this.index + 1) % this.items.length;
        this.zoomed = false;
    },

    toggleZoom() {
        this.zoomed = !this.zoomed;
    },

    close() {
        this.open = false;
        this.zoomed = false;
    },

    openGalleryDetails() {
        const item = this.current();
        if (!item?.sdToken) return;
        this.close();
        try {
            Alpine.store('sdgallery')?.open?.(item.sdToken);
        } catch (_) {}
    },

    async downloadCurrent() {
        const item = this.current();
        if (!item?.src) return;
        const fallbackName = (this.caption() || 'image').replace(/[^a-zA-Z0-9._-]+/g, '_');
        const link = document.createElement('a');
        link.style.display = 'none';

        if (item.src.startsWith('data:')) {
            const mimeMatch = item.src.match(/^data:image\/([a-z0-9+.-]+);/i);
            const ext = mimeMatch ? mimeMatch[1].replace('jpeg', 'jpg') : 'png';
            link.href = item.src;
            link.download = fallbackName.includes('.') ? fallbackName : `${fallbackName}.${ext}`;
            document.body.appendChild(link);
            link.click();
            link.remove();
            return;
        }

        try {
            const resp = await fetch(item.src);
            if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
            const blob = await resp.blob();
            const url = URL.createObjectURL(blob);
            const ext = (blob.type.split('/')[1] || 'png').replace('jpeg', 'jpg');
            link.href = url;
            link.download = fallbackName.includes('.') ? fallbackName : `${fallbackName}.${ext}`;
            document.body.appendChild(link);
            link.click();
            link.remove();
            setTimeout(() => URL.revokeObjectURL(url), 5000);
        } catch (_) {
            window.open(item.src, '_blank', 'noopener');
        }
    },
};
