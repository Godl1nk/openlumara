const UPLOAD_STORE = {
    files: [],

    // _dragDepth counters child enter/leave so inner elements don't flicker the overlay
    dragging: false,
    _dragDepth: 0,

    // -- AI GENERATED CODE (GPT-6.2-Sol) :: 2026-11-26 07:38 +08:00 harness:Codex
    init() {
        if (!document.body.hasAttribute('data-file-upload')) return;

        const preventFileNavigation = event => {
            if (!event.defaultPrevented && this.isFileDrag(event)) event.preventDefault();
        };
        window.addEventListener('dragover', preventFileNavigation);
        window.addEventListener('drop', preventFileNavigation);
    },

    isFileDrag(event) {
        return event.dataTransfer?.types?.includes('Files') ?? false;
    },

    onDragEnter(event) {
        if (!this.isFileDrag(event)) return;
        event.preventDefault();
        this._dragDepth += 1;
        this.dragging = true;
    },

    onDragOver(event) {
        if (!this.isFileDrag(event)) return;
        event.preventDefault(); // marks the window as an accepted drop target
        event.dataTransfer.dropEffect = 'copy';
    },

    onDragLeave(event) {
        if (!this.isFileDrag(event)) return;
        this._dragDepth = Math.max(0, this._dragDepth - 1);
        if (this._dragDepth === 0) this.dragging = false;
    },

    onDrop(event) {
        this._dragDepth = 0;
        this.dragging = false;
        if (!this.isFileDrag(event)) return; // let text drops keep native behavior (e.g. into the textarea)
        event.preventDefault();

        this.enqueueFiles(event.dataTransfer.files);
    },

    addFile(event) {
        this.enqueueFiles(event.target.files);
        event.target.value = "";
    },

    // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 18:20 +08:00 harness:Claude
    _nextId: 1,

    enqueueFiles(files) {
        for (const file of files) {
            this.files.push({ localId: this._nextId++, file, name: file.name, size: file.size });
            this._startUpload(this.files.at(-1));
        }
    },

    _startUpload(entry) {
        // fetch can't tell how far an upload is
        const request = new XMLHttpRequest();
        Object.assign(entry, {
            request, status: 'uploading', progress: 0, uploadId: null, error: '',
            finished: new Promise(resolve => { request.onloadend = resolve; }),
        });
        const fail = error => Object.assign(entry, { status: 'error', error });

        request.upload.onprogress = event => {
            entry.progress = Math.min(99, Math.round((event.loaded / event.total) * 100));
        };
        request.onload = () => {
            const { success, data } = request.response ?? {};
            if (success) Object.assign(entry, { status: 'uploaded', progress: 100, uploadId: data.id });
            else fail(data || `Upload failed (HTTP ${request.status})`);
        };
        request.onerror = () => fail('Network error while uploading');

        const form = new FormData();
        form.append('file', entry.file);
        request.open('POST', '/api/uploads');
        request.setRequestHeader('X-OpenLumara', '1');
        request.responseType = 'json';
        request.send(form);
    },

    retryFile(index) {
        this._startUpload(this.files[index]);
    },

    removeFile(index) {
        const [entry] = this.files.splice(index, 1);
        entry.request.abort();
        if (entry.uploadId) fetch(`/api/uploads/${entry.uploadId}`, { method: 'DELETE' });
    },

    hasUploading() {
        return this.files.some(entry => entry.status === 'uploading');
    },

    formatSize(bytes) {
        if (bytes < 1024) return `${bytes} B`;
        if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(bytes < 10240 ? 1 : 0)} KB`;
        return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
    },

    async pasteImage(event) {
        const items = event.clipboardData?.items;
        if (!items) return;

        for (const item of items) {
            if (item.type.startsWith('image/')) {
                const blob = item.getAsFile();
                if (blob) {
                    const timestamp = Date.now();
                    const ext = blob.type.split('/')[1] || 'png';
                    const file = new File([blob], `pasted-image-${timestamp}.${ext}`, {
                        type: blob.type
                    });
                    this.enqueueFiles([file]);
                }
            }
        }
    },

    clear() {
        this.files = [];
        this.processed = [];
        this.dragging = false;
        this._dragDepth = 0;
    }
};
