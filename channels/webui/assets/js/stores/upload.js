// -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-16 15:15 +08:00 harness:Antigravity
const _uploadXhrs = new Map();
const _uploadPromises = new Map();
let _uploadSeq = 0;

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

        const files = event.dataTransfer?.files;
        if (files?.length) this.enqueueFiles(files);
    },

    addFile(event) {
        const selected = event.target?.files;
        if (selected?.length) this.enqueueFiles(selected);
        if (event.target) event.target.value = "";
    },

    enqueueFiles(fileList) {
        for (const file of Array.from(fileList || [])) {
            const localId = `u_${Date.now()}_${++_uploadSeq}`;
            this.files.push({
                localId,
                file,
                name: file.name || 'upload',
                size: file.size || 0,
                status: 'uploading',
                progress: 0,
                uploadId: null,
                error: '',
            });
            const entry = this.files[this.files.length - 1];
            this._startUpload(entry);
        }
    },

    _findEntry(localId) {
        return this.files.find(item => item.localId === localId) || null;
    },

    _startUpload(entry) {
        const localId = entry.localId;
        entry.status = 'uploading';
        entry.progress = 0;
        entry.error = '';
        entry.uploadId = null;

        const promise = new Promise(resolve => {
            const xhr = new XMLHttpRequest();
            _uploadXhrs.set(localId, xhr);

            const finish = () => {
                _uploadXhrs.delete(localId);
                _uploadPromises.delete(localId);
                resolve();
            };

            xhr.open('POST', '/api/uploads', true);
            xhr.withCredentials = true;
            xhr.setRequestHeader('X-OpenLumara', '1');

            xhr.upload.onprogress = event => {
                const current = this._findEntry(localId);
                if (!current) return;
                if (event.lengthComputable && event.total > 0) {
                    const pct = Math.min(99, Math.round((event.loaded / event.total) * 100));
                    current.progress = Math.max(current.progress, pct);
                }
            };

            xhr.onload = () => {
                const current = this._findEntry(localId);
                if (!current) {
                    // Removed mid-flight; clean up any staged file server-side.
                    try {
                        const parsed = JSON.parse(xhr.responseText || '{}');
                        if (parsed?.success && parsed?.data?.id) {
                            this._deleteServerUpload(parsed.data.id);
                        }
                    } catch (_) {}
                    finish();
                    return;
                }

                let parsed = null;
                try {
                    parsed = JSON.parse(xhr.responseText || '{}');
                } catch (_) {}

                if (xhr.status >= 200 && xhr.status < 300 && parsed?.success && parsed?.data?.id) {
                    current.status = 'uploaded';
                    current.progress = 100;
                    current.uploadId = parsed.data.id;
                    current.error = '';
                } else {
                    current.status = 'error';
                    current.error = (typeof parsed?.data === 'string' && parsed.data)
                        ? parsed.data
                        : `Upload failed (HTTP ${xhr.status || 'network'})`;
                }
                finish();
            };

            xhr.onerror = () => {
                const current = this._findEntry(localId);
                if (current) {
                    current.status = 'error';
                    current.error = 'Network error while uploading';
                }
                finish();
            };

            xhr.onabort = () => {
                finish();
            };

            const form = new FormData();
            form.append('file', entry.file, entry.name);
            try {
                xhr.send(form);
            } catch (err) {
                const current = this._findEntry(localId);
                if (current) {
                    current.status = 'error';
                    current.error = err?.message || 'Failed to start upload';
                }
                finish();
            }
        });

        _uploadPromises.set(localId, promise);
        return promise;
    },

    retryFile(index) {
        const entry = this.files[index];
        if (!entry || entry.status === 'uploading') return;
        this._startUpload(entry);
    },

    _deleteServerUpload(uploadId) {
        if (!uploadId) return;
        fetch(`/api/uploads/${encodeURIComponent(uploadId)}`, {
            method: 'DELETE',
            headers: { 'X-OpenLumara': '1' },
        }).catch(() => {});
    },

    removeFile(index) {
        const entry = this.files[index];
        if (!entry) return;
        const xhr = _uploadXhrs.get(entry.localId);
        if (xhr) {
            try { xhr.abort(); } catch (_) {}
            _uploadXhrs.delete(entry.localId);
        }
        _uploadPromises.delete(entry.localId);
        if (entry.uploadId) {
            this._deleteServerUpload(entry.uploadId);
        }
        this.files.splice(index, 1);
    },

    hasUploading() {
        return this.files.some(item => item.status === 'uploading');
    },

    hasErrors() {
        return this.files.some(item => item.status === 'error');
    },

    firstError() {
        const failed = this.files.find(item => item.status === 'error');
        return failed ? `${failed.name}: ${failed.error || 'Upload failed'}` : '';
    },

    readyUploadIds() {
        return this.files
            .filter(item => item.status === 'uploaded' && item.uploadId)
            .map(item => item.uploadId);
    },

    async waitForUploads() {
        const pending = this.files
            .map(item => _uploadPromises.get(item.localId))
            .filter(Boolean);
        if (pending.length) {
            await Promise.all(pending);
        }
    },

    formatSize(bytes) {
        const size = Number(bytes || 0);
        if (size < 1024) return `${size} B`;
        if (size < 1024 * 1024) return `${(size / 1024).toFixed(size < 10240 ? 1 : 0)} KB`;
        return `${(size / (1024 * 1024)).toFixed(1)} MB`;
    },

    async pasteImage(event) {
        const items = event.clipboardData?.items;
        if (!items) return;

        const pasted = [];
        for (const item of items) {
            if (item.type.startsWith('image/')) {
                const blob = item.getAsFile();
                if (blob) {
                    const timestamp = Date.now();
                    const ext = blob.type.split('/')[1] || 'png';
                    pasted.push(new File([blob], `pasted-image-${timestamp}.${ext}`, {
                        type: blob.type
                    }));
                }
            }
        }
        if (pasted.length) this.enqueueFiles(pasted);
    },

    clear(options = {}) {
        const keepServerFiles = Boolean(options?.keepServerFiles);
        for (const entry of this.files) {
            const xhr = _uploadXhrs.get(entry.localId);
            if (xhr) {
                try { xhr.abort(); } catch (_) {}
                _uploadXhrs.delete(entry.localId);
            }
            _uploadPromises.delete(entry.localId);
            if (!keepServerFiles && entry.uploadId) {
                this._deleteServerUpload(entry.uploadId);
            }
        }
        this.files = [];
        this.processed = [];
        this.dragging = false;
        this._dragDepth = 0;
    }
};
