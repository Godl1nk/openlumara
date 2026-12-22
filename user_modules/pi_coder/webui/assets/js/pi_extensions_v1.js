// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 14:40 +08:00 harness:Claude
// The Extensions screen of the Pi page: install, switch on/off, set up, update and remove Pi extensions.
(() => {
    const prefix = "/api/ext/pi_coder/";
    const LINK_RE = /^(?:(?:git|npm):|https?:\/\/|(?:pi|npm)\s+(?:install|i)\s|(?:www\.)?github\.com\/|@?[\w.-]+\/[\w.-]+$)/i;
    const JOB_VERBS = { install: ["Installing", "Installed"], update: ["Updating", "Updated"], remove: ["Removing", "Removed"] };
    const errMsg = error => typeof error === "string" ? error : error?.message || "The request failed.";
    const shortName = source => source.replace(/^(npm:|git:github\.com\/|git:)/, "");

    document.addEventListener("alpine:init", () => {
        Alpine.store("piExtensions", {
            items: [],
            loaded: false,
            shellAllowed: true,
            job: null,
            error: "",
            sending: false,
            query: "",
            results: [],
            searching: false,
            searchedFor: null,
            searchError: "",
            settings: null,

            get working() {
                return this.sending || Boolean(this.job);
            },

            async load() {
                clearTimeout(this._timer);
                try {
                    this._apply(await simpleApiFetch(prefix + "extensions"));
                } catch (error) {
                    this.error = errMsg(error);
                }
                if (Alpine.store("piCoder").extensionsOpen && this.searchedFor === null) this.search();
            },

            _apply(state) {
                const finished = this.job && !state.job ? this.job : null;
                Object.assign(this, { items: state.items, job: state.job, error: state.error, shellAllowed: state.shell_allowed, loaded: true });
                this._syncSettingsPanel(state.raw);
                if (finished && !state.error) {
                    if (finished.action === "install") this.query = "";
                    Alpine.store("ui").toast(`${JOB_VERBS[finished.action][1]} ${shortName(finished.source)}.`);
                    if (finished.action === "install") this.search();
                }
                clearTimeout(this._timer);
                if (this.job) this._timer = setTimeout(() => this.load(), 1200);
            },

            // saving the settings panel sends everything it loaded, which would bring the old list back
            _syncSettingsPanel(raw) {
                const panel = Alpine.store("settings");
                for (const tree of [panel?.categories, panel?.originalCategories]) {
                    const field = tree?.user_modules?.settings?.pi_coder?.value?.extensions;
                    if (field) field.value = raw;
                }
            },

            async _send(action, source, content = "") {
                this.sending = true;
                try {
                    this._apply(await simpleApiPost(prefix + "extension_change", { action, source, content }));
                    return "";
                } catch (error) {
                    return errMsg(error);
                } finally {
                    this.sending = false;
                }
            },

            async change(action, item) {
                this.error = await this._send(action, item.source) || this.error;
            },

            install(source, name = source) {
                if (!window.confirm(`Install ${name}?\n\nIts code will run on your server with the same access as Pi.`)) return;
                return this.change("install", { source });
            },

            remove(item) {
                if (!window.confirm(`Remove ${item.name}? Its saved settings are kept in case you add it again.`)) return;
                return this.change("remove", item);
            },

            has(name) {
                return this.items.some(item => item.name === name);
            },

            countLabel() {
                const count = this.items.filter(item => item.enabled).length;
                return this.shellAllowed && count ? `${count} on` : "off";
            },

            jobLabel() {
                return this.job ? `${JOB_VERBS[this.job.action][0]} ${shortName(this.job.source)}…` : "";
            },

            isLink() {
                return LINK_RE.test(this.query.trim());
            },

            async search() {
                if (this.isLink()) return;
                const query = this.query.trim();
                this.searchedFor = query;
                this.searching = true;
                this.searchError = "";
                try {
                    const found = await simpleApiFetch(prefix + "extension_search?" + new URLSearchParams({ q: query }));
                    if (this.searchedFor === query) this.results = found;
                } catch (error) {
                    if (this.searchedFor === query) [this.results, this.searchError] = [[], errMsg(error)];
                } finally {
                    if (this.searchedFor === query) this.searching = false;
                }
            },

            searchLabel() {
                if (this.searchError) return this.searchError;
                if (this.searching && !this.results.length) return "Searching…";
                if (!this.results.length) return this.searchedFor ? "Nothing found." : "";
                return this.searchedFor ? "Results from npm" : "Popular on npm";
            },

            foundLabel(found) {
                const downloads = new Intl.NumberFormat("en", { notation: "compact" }).format(found.downloads);
                return [found.publisher && `by ${found.publisher}`, `${downloads} downloads a week`].filter(Boolean).join(" · ");
            },

            async toggleSettings(item) {
                if (this.settings?.source === item.source) return void (this.settings = null);
                try {
                    const found = await simpleApiFetch(prefix + "extension_settings?" + new URLSearchParams({ source: item.source }));
                    this.settings = { ...found, name: "", value: "", error: "" };
                } catch (error) {
                    this.error = errMsg(error);
                }
            },

            addKey() {
                const form = this.settings;
                if (!form.name || !form.value.trim()) return;
                try {
                    const current = JSON.parse(form.content.trim() || "{}");
                    form.content = JSON.stringify({ ...current, [form.name]: form.value.trim() }, null, 2);
                    Object.assign(form, { name: "", value: "", error: "" });
                } catch (error) {
                    form.error = `Fix the text below first: ${errMsg(error)}`;
                }
            },

            async saveSettings() {
                const error = await this._send("settings", this.settings.source, this.settings.content);
                if (error) return void (this.settings.error = error);
                this.settings = null;
                Alpine.store("ui").toast("Saved. Pi uses it from the next run.");
            },
        });
    });
})();
