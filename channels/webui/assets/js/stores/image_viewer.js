// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 18:20 +08:00 harness:Claude
const IMAGE_VIEWER_STORE = {
    open: false,
    items: [],
    index: 0,
    zoomed: false,

    init() {
        document.addEventListener('click', event => {
            const image = event.target.closest?.('#messages img');
            if (!image || !this._canOpen(image)) return;
            event.preventDefault();
            event.stopPropagation();

            const images = [...document.querySelectorAll('#messages img')].filter(this._canOpen);
            this.items = images.map(element => ({
                src: element.currentSrc || element.src,
                alt: element.alt,
                sdToken: element.dataset.img
            }));
            this._show(images.indexOf(image));
            this.open = true;
        });
    },

    // leaves out icons and the pictures Pi Coder opens itself
    _canOpen(image) {
        const { width, height } = image.getBoundingClientRect();
        const isIcon = width > 0 && width < 36 && height > 0 && height < 36;
        return Boolean(image.getAttribute('src')) && !isIcon &&
            !image.closest('.pi-inline-term, .pi-img-thumb, button, .tool-header');
    },

    _show(index) {
        this.index = (index + this.items.length) % this.items.length;
        this.zoomed = false;
    },

    current() {
        return this.items[this.index];
    },

    caption() {
        const { src, alt } = this.current();
        if (alt) return alt;
        return /^(data|blob):/.test(src) ? 'Image' : decodeURIComponent(new URL(src).pathname.split('/').pop());
    },

    prev() {
        this._show(this.index - 1);
    },

    next() {
        this._show(this.index + 1);
    },

    toggleZoom() {
        this.zoomed = !this.zoomed;
    },

    close() {
        this.open = false;
    },

    openGalleryDetails() {
        this.close();
        Alpine.store('sdgallery').open(this.current().sdToken);
    },

    downloadCurrent() {
        const link = document.createElement('a');
        link.href = this.current().src;
        link.download = this.caption().replace(/[^a-zA-Z0-9._-]+/g, '_');
        link.target = '_blank';
        link.click();
    }
};
