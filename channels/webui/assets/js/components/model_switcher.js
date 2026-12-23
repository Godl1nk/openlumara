// -- AI GENERATED CODE (GPT-6) :: 2026-11-21 17:42:04 +08:00 harness:Codex
/*
 * Multi-Provider API & Model Management Component
 * Controls the header quick switcher and the API settings page.
 */

const PRESET_URLS = {
    custom: "",
    openai: "https://api.openai.com/v1",
    openrouter: "https://openrouter.ai/api/v1",
    deepseek: "https://api.deepseek.com/v1",
    ollama: "http://localhost:11434/v1",
    llamacpp: "http://localhost:8080/v1",
    groq: "https://api.groq.com/openai/v1",
    together: "https://api.together.xyz/v1",
    mistral: "https://api.mistral.ai/v1"
};
function syncContextPill(maxContext) {
    if (maxContext && Alpine.store("system") && Alpine.store("system").data) {
        Alpine.store("system").data.max_context = Number(maxContext);
    }
}

function providerLabel(provider, providers) {
    const duplicate = providers.some(other => other.id !== provider.id && other.name === provider.name);
    return duplicate ? (provider.name || "Provider") + " · " + provider.id : provider.name || provider.id;
}

function syncManagedModelSetting(key, value) {
    const store = Alpine.store("settings");
    for (const tree of [store?.categories, store?.originalCategories]) {
        const field = tree?.model?.settings?.[key];
        if (field) field.value = value;
    }
}

// -- AI GENERATED CODE (GPT-6.2-Sol) :: 2026-11-23 21:59 +08:00 harness:Codex
const MODEL_OPTION_MODES = { context_length: ["auto"], thinking_effort: ["default", "none"] };
const THINKING_OPTION_LABELS = new Map([
    ["default", "Default"], ["none", "None"], ["low", "Low"],
    ["medium", "Medium"], ["high", "High"], ["xhigh", "xhigh"], ["max", "Max"]
]);
const contextTokenFormat = new Intl.NumberFormat();

function modelOptionValue(field, value) {
    const text = String(value ?? "").trim();
    const folded = text.toLowerCase();
    if (MODEL_OPTION_MODES[field].includes(folded) || (field === "thinking_effort" && THINKING_OPTION_LABELS.has(folded))) {
        return folded;
    }
    if (/^[0-9]+$/.test(text)) return text.replace(/^0+(?=[0-9])/, "");
    return text || MODEL_OPTION_MODES[field][0];
}

function modelOptionLabel(field, value) {
    if (field === "context_length") return value === "auto" ? "Auto" : contextTokenFormat.format(Number(value));
    return THINKING_OPTION_LABELS.get(value) ?? value;
}

// -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-06 19:25 +08:00 harness:Antigravity
function compactContextLabel(value) {
    const normalized = modelOptionValue("context_length", value);
    if (normalized === "auto") return "Auto";
    const tokens = Number(normalized);
    if (!Number.isFinite(tokens) || tokens <= 0) return "";
    if (tokens >= 1000000) return `${+(tokens / 1000000).toFixed(1)}M`;
    if (tokens >= 1024 && tokens % 1024 === 0) return `${tokens / 1024}K`;
    if (tokens >= 1000) return `${Math.round(tokens / 1000)}K`;
    return String(tokens);
}


const MODEL_MANAGER_STORE = {
    providers: [],
    currentChatModel: "",
    globalThinking: null,
    imageModel: "dall-e-3",
    currentProviderId: "",
    imageProviderId: "",
    disabledModels: [],
    selecting: false,
    loading: false,
    optionsError: false,
    modelOptionsRequest: null,
    modelOptionDefaults: {},
    savingOptions: {},
    pickerOrder: [],
    savingPickerOrder: false,

    async fetchProviders() {
        this.loading = true;
        try {
            const res = await simpleApiFetch("/api/providers");
            if (res) {
                this.providers = Array.isArray(res.providers) ? res.providers : [];
                this.currentChatModel = res.current_model || this.currentChatModel || "";
                this.globalThinking = res.enable_thinking ?? null;
                this.imageModel = res.image_model || this.imageModel || "dall-e-3";
                this.currentProviderId = res.provider_id || "";
                this.imageProviderId = res.image_provider_id || "";
                this.disabledModels = res.disabled_models || [];
                this.modelOptionDefaults = res.model_option_defaults || {};
                this.pickerOrder = Array.isArray(res.model_picker_order) ? res.model_picker_order : [];
            }
            return Boolean(res);
        } catch (e) {
            return false;
        } finally {
            this.loading = false;
        }
    },
    // -- AI GENERATED CODE (GPT-6.2-Sol) :: 2026-11-23 20:58 +08:00 harness:Codex
    loadModelOptions() {
        return this.modelOptionsRequest ??= this.fetchProviders().then(async loaded => {
            const settings = Alpine.store("settings");
            if (loaded && !this.hasCatalog) await settings.fetchModels();
            this.optionsError = !loaded || (!this.hasCatalog && Boolean(settings.modelsLoadError));
        }).finally(() => { this.modelOptionsRequest = null; });
    },

    selectedKey(image = false) {
        return JSON.stringify(image ? [this.imageProviderId, this.imageModel] : [this.currentProviderId, this.currentChatModel]);
    },

    get activeModelRef() {
        const prov = this.providers.find(provider => provider.enabled && provider.id === this.currentProviderId);
        const model = prov?.models.find(entry => entry.enabled && entry.id === this.currentChatModel);
        return model ? { prov, model } : null;
    },

    get hasCatalog() {
        return this.providers.some(provider => provider.models?.length) ||
            (this.providers.length > 0 && this.providers.every(provider => !provider.enabled));
    },

    modelOptions(image = false) {
        const options = [];
        // -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-06 19:25 +08:00 harness:Antigravity
        const add = (name, providerId = "", label = name, provider = "", meta = {}) => {
            options.push({
                name, providerId, label, provider,
                providerName: meta.providerName || provider || "",
                contextLabel: meta.contextLabel || "",
                effortLabel: meta.effortLabel || "",
                tempLabel: meta.tempLabel || "",
                key: JSON.stringify([providerId, name]),
                disabled: false
            });
        };
        if (this.hasCatalog) {
            const providers = this.providers.filter(provider => provider.enabled);
            for (const provider of providers) {
                const fullProvider = providerLabel(provider, providers);
                const label = providers.length > 1 ? fullProvider : "";
                for (const model of provider.models) {
                    if (model.enabled && Boolean(model.is_image) === image) {
                        const effortVal = modelOptionValue("thinking_effort", model.thinking_effort);
                        const effortLabel = effortVal && effortVal !== "default" ? modelOptionLabel("thinking_effort", effortVal) : "";
                        const tempRaw = String(model.temperature ?? "").trim().toLowerCase();
                        const tempLabel = tempRaw && tempRaw !== "default" && tempRaw !== "omit" ? `T ${model.temperature}` : "";
                        add(
                            model.id,
                            provider.id,
                            label ? model.id + " (" + label + ")" : model.id,
                            label,
                            {
                                providerName: fullProvider,
                                contextLabel: compactContextLabel(model.context_length),
                                effortLabel,
                                tempLabel
                            }
                        );
                    }
                }
            }
        } else if (!image) {
            const disabled = new Set(this.disabledModels.map(name => name.toLowerCase()));
            for (const name of Alpine.store("settings")?.cachedModels || []) {
                if (!disabled.has(name.toLowerCase())) add(name);
            }
        }
        if (!image && this.pickerOrder.length) {
            const ranks = new Map(this.pickerOrder.map((pair, index) => [JSON.stringify(pair), index]));
            const rank = option => ranks.get(option.key) ?? this.pickerOrder.length;
            options.sort((left, right) => rank(left) - rank(right));
        }
        const current = image ? this.imageModel : this.currentChatModel;
        const key = this.selectedKey(image);
        if (current && !options.some(option => option.key === key)) {
            options.unshift({
                name: current, key, label: current + " (current)",
                provider: "", providerName: "", contextLabel: "", effortLabel: "", tempLabel: "",
                disabled: true
            });
        }
        return options;
    },

    // -- AI GENERATED CODE (GPT-6.2-Sol) :: 2026-12-06 18:42 +08:00 harness:Codex
    async movePickerModel(source, target) {
        if (this.savingPickerOrder || source === target) return;
        const keys = this.modelOptions().filter(option => !option.disabled).map(option => option.key);
        const from = keys.indexOf(source);
        const to = keys.indexOf(target);
        if (from < 0 || to < 0) return;
        keys.splice(from, 1);
        keys.splice(to, 0, source);

        const visible = new Set(keys);
        const order = [...keys.map(key => JSON.parse(key)),
            ...this.pickerOrder.filter(pair => !visible.has(JSON.stringify(pair)))];
        this.savingPickerOrder = true;
        try {
            this.pickerOrder = await simpleApiPost("/api/model/order", { order });
        } finally {
            this.savingPickerOrder = false;
        }
    },

    // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 17:30 +08:00 harness:Claude
    // another device, /model or the AI can switch it too
    showSelected({ name, provider_id, thinking_effort, max_context }) {
        this.currentChatModel = name;
        this.currentProviderId = provider_id || "";
        syncManagedModelSetting("name", name);
        syncManagedModelSetting("provider_id", this.currentProviderId);
        if (this.activeModelRef) this.activeModelRef.model.thinking_effort = thinking_effort;
        syncContextPill(max_context);
    },

    async selectModel(key, image = false) {
        if (this.selecting || key === this.selectedKey(image)) return;
        const option = this.modelOptions(image).find(item => item.key === key);
        if (!option || option.disabled) return;
        this.selecting = true;
        try {
            const result = await simpleApiPost(image ? "/api/model/image/set" : "/api/model/set", {
                name: option.name, provider_id: option.providerId
            });
            if (image) {
                this.imageModel = result.image_model;
                this.imageProviderId = result.provider_id || "";
                syncManagedModelSetting("image_model", this.imageModel);
                syncManagedModelSetting("image_provider_id", this.imageProviderId);
            } else {
                this.showSelected(result);
                if (result.connection_error) alert("Model saved. Connection failed: " + result.connection_error);
            }
        } catch (error) {
            alert("Failed to select model: " + error);
        } finally {
            this.selecting = false;
        }
    },

    modelOptionPresets(model, field) {
        const stored = model?.[field + "_options"];
        const options = [...(Array.isArray(stored) ? stored : this.modelOptionDefaults[field] ?? []), model?.[field]];
        if (field === "thinking_effort" && !Array.isArray(stored)) options.push(model?.previous_thinking_effort);
        return [...new Set(options.map(value => modelOptionValue(field, value)))]
            .filter(value => !MODEL_OPTION_MODES[field].includes(value));
    },

    modelOptionMenu(model, field) {
        return [...MODEL_OPTION_MODES[field], ...this.modelOptionPresets(model, field)];
    },

    isSavingOption(prov, model, field) {
        return Boolean(this.savingOptions[JSON.stringify([prov.id, model.id, field])]);
    },

    async saveModelOption({ prov, model }, field, value) {
        const pending = JSON.stringify([prov.id, model.id, field]);
        if (this.savingOptions[pending]) return false;

        const optionsKey = field + "_options";
        const key = Array.isArray(value) ? optionsKey : field;
        this.savingOptions[pending] = true;
        try {
            const result = await simpleApiPost("/api/provider/model/update", {
                provider_id: prov.id,
                model_id: model.id,
                settings: { [key]: value }
            });
            const current = this.providers.find(provider => provider.id === prov.id)?.models.find(entry => entry.id === model.id) ?? model;
            current[field] = result.model[field];
            if (Object.hasOwn(result.model, optionsKey)) current[optionsKey] = result.model[optionsKey];
            if (field === "thinking_effort") current.previous_thinking_effort = result.model.previous_thinking_effort;
            if (field === "context_length" && this.selectedKey() === JSON.stringify([prov.id, model.id])) {
                syncContextPill(result.max_context);
            }
            return true;
        } finally {
            delete this.savingOptions[pending];
        }
    }
};

function modelOptionEditor(prov, model, field) {
    const manager = () => Alpine.store("modelManager");
    return {
        draft: "",
        error: "",
        get options() {
            return manager().modelOptionPresets(model, field);
        },
        get saving() {
            return manager().isSavingOption(prov, model, field);
        },
        async editOption(value, remove = false) {
            if (this.saving || !value.trim()) return;
            const option = modelOptionValue(field, value);
            if (!remove && (this.options.includes(option) || MODEL_OPTION_MODES[field].includes(option))) {
                this.error = "This option is already available.";
                return;
            }
            this.error = "";
            const updated = remove ? this.options.filter(item => item !== option) : [...this.options, option];
            try {
                if (await manager().saveModelOption({ prov, model }, field, updated) && !remove) this.draft = "";
            } catch (error) {
                this.error = String(error);
            }
        }
    };
}

function modelQuickSwitch() {
    return {
        effortSaving: false,
        pickerOpen: false,
        effortOpen: false,
        pickerSearch: "",

        // -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-06 19:25 +08:00 harness:Antigravity
        togglePicker() {
            this.effortOpen = false;
            this.pickerOpen = !this.pickerOpen;
            if (!this.pickerOpen) {
                this.pickerSearch = "";
            } else {
                this.$nextTick(() => this.$refs.pickerSearchInput?.focus());
            }
        },

        closePicker(restoreFocus = false) {
            this.pickerOpen = false;
            this.pickerSearch = "";
            if (restoreFocus) this.$refs.pickerTrigger?.focus();
        },

        toggleEffort() {
            this.pickerOpen = false;
            this.pickerSearch = "";
            if (!this.effortBusy) this.effortOpen = !this.effortOpen;
        },

        closeEffort(restoreFocus = false) {
            this.effortOpen = false;
            if (restoreFocus) this.$refs.effortTrigger?.focus();
        },

        focusPickerOption(direction) {
            this.effortOpen = false;
            this.pickerOpen = true;
            this.$nextTick(() => {
                const options = [...(this.$refs.pickerPanel?.querySelectorAll(".model-picker-option:enabled") || [])];
                if (!options.length) return;
                const current = options.indexOf(document.activeElement);
                const initial = direction > 0 ? 0 : options.length - 1;
                options[current < 0 ? initial : (current + direction + options.length) % options.length].focus();
            });
        },

        focusEffortOption(direction) {
            if (this.effortBusy) return;
            this.pickerOpen = false;
            this.effortOpen = true;
            this.$nextTick(() => {
                const options = [...(this.$refs.effortPanel?.querySelectorAll(".effort-picker-option:enabled") || [])];
                if (!options.length) return;
                const current = options.indexOf(document.activeElement);
                const initial = direction > 0 ? 0 : options.length - 1;
                options[current < 0 ? initial : (current + direction + options.length) % options.length].focus();
            });
        },

        get filteredModelOptions() {
            const all = Alpine.store("modelManager").modelOptions();
            const query = this.pickerSearch.trim().toLowerCase();
            if (!query) return all;
            return all.filter(option =>
                option.name.toLowerCase().includes(query) ||
                (option.providerName || "").toLowerCase().includes(query) ||
                (option.effortLabel || "").toLowerCase().includes(query)
            );
        },

        get pickerHeaderMeta() {
            const options = Alpine.store("modelManager").modelOptions().filter(option => !option.disabled);
            const names = [...new Set(options.map(option => option.providerName).filter(Boolean))];
            if (names.length === 1) return `${names[0]} · ${options.length}`;
            return `${options.length} model${options.length === 1 ? "" : "s"}`;
        },

        async selectEffortOption(value) {
            this.closeEffort(true);
            await this.setEffort(value);
        },

        get activeModelRef() {
            return Alpine.store("modelManager")?.activeModelRef;
        },

        get currentEffort() {
            const model = this.activeModelRef?.model;
            if (model) return modelOptionValue("thinking_effort", model.thinking_effort);

            const settings = Alpine.store("settings")?.categories?.model?.settings;
            const custom = String(settings?.custom_reasoning_effort?.value || "").trim();
            if (custom) return custom;

            const preset = String(settings?.reasoning_effort?.value || "").trim().toLowerCase();
            return preset && preset !== "none" ? preset : "default";
        },

        get effortOptions() {
            const model = this.activeModelRef?.model ?? { thinking_effort: this.currentEffort };
            return Alpine.store("modelManager").modelOptionMenu(model, "thinking_effort");
        },

        get effortBusy() {
            const manager = Alpine.store("modelManager");
            const ref = this.activeModelRef;
            return this.effortSaving || manager.loading || manager.selecting ||
                Boolean(ref && manager.isSavingOption(ref.prov, ref.model, "thinking_effort"));
        },

        async setEffort(value, select) {
            if (!value || this.effortBusy) return;
            this.effortSaving = true;
            try {
                const ref = this.activeModelRef;
                if (ref) {
                    await Alpine.store("modelManager").saveModelOption(ref, "thinking_effort", value);
                } else {
                    // no provider entry (legacy single-endpoint setup): fall
                    // back to the global reasoning effort
                    const effort = value === "default" ? "none" : value;
                    await simpleApiPost("/api/model/effort/set", {
                        effort,
                        custom: ""
                    });
                    syncManagedModelSetting("reasoning_effort", effort);
                    syncManagedModelSetting("custom_reasoning_effort", "");
                }
            } catch (err) {
                alert("Failed to set reasoning effort: " + err);
            } finally {
                if (select) select.value = this.currentEffort;
                this.effortSaving = false;
            }
        }
    };
}

function modelPickerOrderEditor() {
    return {
        dragging: null,
        dropTarget: null,
        status: "",
        get orderOptions() {
            return Alpine.store("modelManager").modelOptions().filter(option => !option.disabled);
        },
        startDrag(event, key) {
            event.dataTransfer.effectAllowed = "move";
            event.dataTransfer.setData("text/plain", key);
            this.dragging = key;
        },
        endDrag() {
            this.dragging = null;
            this.dropTarget = null;
        },
        async move(source, target) {
            this.endDrag();
            if (!source || !target || source === target || Alpine.store("modelManager").savingPickerOrder) return;
            this.status = "";
            try {
                await Alpine.store("modelManager").movePickerModel(source, target);
                this.status = "Order saved.";
            } catch (error) {
                this.status = "Could not save order. " + error;
            }
        }
    };
}

function providerManagerComponent() {
    return {
        preset: "custom",
        formUrl: "",
        formKey: "",
        formFormat: "auto",
        testing: false,
        testResult: null,
        adding: false,
        formError: "",
        editingProviderId: null,
        searchTerms: {},
        collapsedMap: {},
        advancedModels: {},

        init() {
            return Alpine.store("modelManager").loadModelOptions();
        },

        get providers() {
            return Alpine.store("modelManager")?.providers || [];
        },

        get providersLoading() {
            return Alpine.store("modelManager")?.loading || false;
        },

        get currentChatModel() {
            return Alpine.store("modelManager")?.currentChatModel || "";
        },

        get imageModel() {
            return Alpine.store("modelManager")?.imageModel || "";
        },

        isSelected(prov, model, image = false) {
            const manager = Alpine.store("modelManager");
            return manager.selectedKey(image) === JSON.stringify([prov.id, model.id]);
        },

        _modelKey(prov, model) {
            return prov.id + ":" + model.id;
        },

        isModelAdvancedOpen(prov, model) {
            return Boolean(this.advancedModels[this._modelKey(prov, model)]);
        },

        toggleModelAdvanced(prov, model) {
            const key = this._modelKey(prov, model);
            this.advancedModels[key] = !this.advancedModels[key];
        },

        modelAdvancedValue(model, key) {
            const value = model?.[key];
            return value === undefined || value === null || value === "" ? "default" : value;
        },

        modelAdvancedNumber(model, key) {
            const value = model?.[key];
            return value === undefined || value === null || value === "" || value === "default" ? "" : value;
        },

        modelDeveloperRoleValue(model) {
            const value = model?.use_developer_role;
            if (value === true || value === "true" || value === "on") return "on";
            if (value === false || value === "false" || value === "off") return "off";
            return "default";
        },

        modelCustomFieldsText(model) {
            const value = model?.custom_fields;
            if (!value || value === "default" || typeof value !== "object" || Array.isArray(value)) return "";
            return JSON.stringify(value, null, 2);
        },

        async updateModelAdvanced(prov, model, key, value, kind = "text", input = null) {
            const previous = model[key];
            let normalized = value;
            if (kind === "int") {
                if (value === "" || value === "default") {
                    normalized = "default";
                } else {
                    const parsed = Number(value);
                    if (!Number.isInteger(parsed) || parsed < 1) {
                        alert("Use a whole number greater than zero, or Default.");
                        if (input) input.value = this.modelAdvancedNumber(model, key);
                        return;
                    }
                    normalized = parsed;
                }
            } else if (kind === "developer") {
                normalized = value === "on" ? true : (value === "off" ? false : "default");
            }

            model[key] = normalized;
            try {
                await simpleApiPost("/api/provider/model/update", {
                    provider_id: prov.id,
                    model_id: model.id,
                    settings: { [key]: normalized }
                });
            } catch (e) {
                model[key] = previous;
                if (input) {
                    input.value = kind === "developer"
                        ? this.modelDeveloperRoleValue(model)
                        : this.modelAdvancedNumber(model, key);
                }
                alert("Failed to update advanced model settings: " + e);
            }
        },

        async updateModelCustomFields(prov, model, text, input) {
            const previous = model.custom_fields;
            let parsed = "default";
            if (text.trim()) {
                try {
                    parsed = JSON.parse(text);
                } catch {
                    parsed = null;
                }
                if (parsed === null || typeof parsed !== "object" || Array.isArray(parsed)) {
                    alert("Custom request fields must be a JSON object, or left empty for Default.");
                    if (input) input.value = this.modelCustomFieldsText(model);
                    return;
                }
            }

            model.custom_fields = parsed;
            try {
                await simpleApiPost("/api/provider/model/update", {
                    provider_id: prov.id,
                    model_id: model.id,
                    settings: { custom_fields: parsed }
                });
            } catch (e) {
                model.custom_fields = previous;
                if (input) input.value = this.modelCustomFieldsText(model);
                alert("Failed to update custom request fields: " + e);
            }
        },

        applyPreset() {
            const url = PRESET_URLS[this.preset];
            if (url) {
                this.formUrl = url;
            }
        },

        async testCurrentEndpoint() {
            if (!this.formUrl.trim()) return;
            this.testing = true;
            this.testResult = null;
            try {
                const res = await simpleApiPost("/api/provider/test", {
                    url: this.formUrl.trim(),
                    key: this.formKey.trim()
                });
                this.testResult = res;
            } catch (e) {
                this.testResult = { success: false, error: (typeof e === "string" ? e : (e?.error || e?.message || "Connection failed")) };
            } finally {
                this.testing = false;
            }
        },

        beginEditProvider(prov) {
            this.editingProviderId = prov.id;
            this.formUrl = prov.url || "";
            this.formKey = prov.key || "";
            this.formFormat = prov.api_format || "auto";
            this.preset = "custom";
            this.testResult = null;
            this.formError = "";
        },

        cancelEditProvider() {
            this.editingProviderId = null;
            this.formUrl = "";
            this.formKey = "";
            this.formFormat = "auto";
            this.preset = "custom";
            this.testResult = null;
            this.formError = "";
        },

        async submitAddProvider() {
            if (!this.formUrl.trim()) return;
            this.adding = true;
            this.formError = "";
            try {
                if (this.editingProviderId) {
                    await simpleApiPost("/api/provider/update", {
                        id: this.editingProviderId,
                        updates: {
                            url: this.formUrl.trim(),
                            key: this.formKey.trim(),
                            api_format: this.formFormat
                        }
                    });
                    this.cancelEditProvider();
                } else {
                    await simpleApiPost("/api/provider/add", {
                        url: this.formUrl.trim(),
                        key: this.formKey.trim(),
                        name: this.preset !== "custom" ? this.preset.toUpperCase() : "",
                        type: "llm",
                        api_format: this.formFormat
                    });
                    // Reset form
                    this.formUrl = "";
                    this.formKey = "";
                    this.preset = "custom";
                    this.testResult = null;
                }
                await Alpine.store("modelManager").fetchProviders();
            } catch (e) {
                this.formError = typeof e === "string" ? e : (e?.error || e?.message || "Failed to save provider");
            } finally {
                this.adding = false;
            }
        },

        formatProviderName(prov) {
            if (!prov || !prov.name) return "Provider";
            if (prov.name === "API_URL_HERE") {
                return "Default Endpoint (Setup needed)";
            }
            return prov.name;
        },

        getProviderTypeBadge(prov) {
            const url = (prov.url || "").toLowerCase();
            if (url.includes("localhost") || url.includes("127.0.0.1") || url.includes("docker.internal")) {
                return "LOCAL";
            }
            if (url.includes("openrouter") || url.includes("swap") || url.includes("litellm")) {
                return "PROXY";
            }
            return "CLOUD";
        },

        maskKey(k) {
            if (!k) return "";
            if (k.length <= 8) return "••••";
            return k.substring(0, 4) + "..." + k.substring(k.length - 4);
        },

        enabledModelCount(prov) {
            return (prov.models || []).filter(m => m.enabled).length;
        },

        isCollapsed(pid) {
            return Boolean(this.collapsedMap[pid]);
        },

        toggleCollapse(pid) {
            this.collapsedMap[pid] = !this.collapsedMap[pid];
        },

        filteredModels(prov) {
            const list = prov.models || [];
            const term = (this.searchTerms[prov.id] || "").toLowerCase().trim();
            if (!term) return list;
            return list.filter(m => (m.id || "").toLowerCase().includes(term));
        },

        async toggleProviderEnabled(prov) {
            try {
                await simpleApiPost("/api/provider/update", {
                    id: prov.id,
                    updates: { enabled: !prov.enabled }
                });
                prov.enabled = !prov.enabled;
            } catch (e) {
                alert("Failed to toggle provider: " + e);
            }
        },

        async removeProvider(prov) {
            if (!confirm(`Delete provider "${prov.name}" and remove all its models?`)) return;
            try {
                await simpleApiPost("/api/provider/delete", { id: prov.id });
                await Alpine.store("modelManager").fetchProviders();
            } catch (e) {
                alert("Failed to delete provider: " + e);
            }
        },

        async refreshProvider(prov) {
            try {
                await simpleApiPost("/api/provider/refresh", { id: prov.id });
                await Alpine.store("modelManager").fetchProviders();
            } catch (e) {
                alert("Failed to refresh models: " + e);
            }
        },

        async setAllModels(prov, enabled) {
            const updates = (prov.models || []).map(m => {
                m.enabled = enabled;
                return simpleApiPost("/api/provider/model/update", {
                    provider_id: prov.id,
                    model_id: m.id,
                    settings: { enabled }
                }).catch(() => null);
            });
            await Promise.all(updates);
        },

        async toggleModelActive(prov, model) {
            const nextState = !model.enabled;
            model.enabled = nextState;
            try {
                await simpleApiPost("/api/provider/model/update", {
                    provider_id: prov.id,
                    model_id: model.id,
                    settings: { enabled: nextState }
                });
            } catch (e) {
                model.enabled = !nextState;
                alert("Failed to update model: " + e);
            }
        },

        async toggleAsImageModel(prov, model) {
            if (model.is_image && this.isSelected(prov, model, true)) {
                alert("Choose a different default image model before removing image capability.");
                return;
            }
            if (!model.is_image && this.isSelected(prov, model)) {
                alert("Choose a different default chat model first. A model cannot be used for both chat and images.");
                return;
            }
            const nextState = !model.is_image;
            model.is_image = nextState;
            try {
                await simpleApiPost("/api/provider/model/update", {
                    provider_id: prov.id,
                    model_id: model.id,
                    settings: { is_image: nextState }
                });
            } catch (e) {
                model.is_image = !nextState;
                alert("Failed to update image capability: " + e);
            }
        },

        async updateModelChoice(prov, model, field, select) {
            try {
                await Alpine.store("modelManager").saveModelOption({ prov, model }, field, select.value);
            } catch (error) {
                alert("Could not update model setting: " + error);
                select.value = modelOptionValue(field, model[field]);
            }
        },

        async updateModelTemperature(prov, model, val) {
            const previous = model.temperature;
            model.temperature = val;
            try {
                await simpleApiPost("/api/provider/model/update", {
                    provider_id: prov.id,
                    model_id: model.id,
                    settings: { temperature: val }
                });
            } catch (e) {
                model.temperature = previous;
                alert("Failed to update temperature: " + e);
            }
        }
    };
}
function imageGenSettingsComponent() {
    return {
        settings: {
            enabled: true,
            ask_before_generate: false,
            endpoint: "auto",
            quality: "high"
        },
        providers: [],
        saving: false,
        pendingSave: false,
        error: "",

        async init() {
            try {
                const res = await simpleApiFetch("/api/ext/stable_diffusion/settings");
                if (res) {
                    this.settings.enabled = res.enabled !== false;
                    this.settings.selected_provider = Boolean(res.selected_provider);
                    this.settings.ask_before_generate = Boolean(res.ask_before_generate);
                    this.settings.endpoint = res.endpoint || "auto";
                    this.settings.quality = res.quality || "high";
                    this.providers = Array.isArray(res.providers) ? res.providers : [];
                    this.error = "";
                }
            } catch (e) {
                this.error = "Could not load image settings: " + (typeof e === "string" ? e : (e?.error || e?.message || "unknown error"));
                const mgr = Alpine.store("modelManager");
                if (mgr) {
                    this.providers = (mgr.providers || []).map(p => ({
                        id: p.id,
                        name: p.name,
                        enabled: p.enabled
                    }));
                }
            }
        },

        async save() {
            if (this.saving) {
                // coalesce rapid toggle/select changes instead of dropping them
                this.pendingSave = true;
                return;
            }
            this.saving = true;
            try {
                do {
                    this.pendingSave = false;
                    await simpleApiPost("/api/ext/stable_diffusion/settings", {
                        enabled: this.settings.enabled,
                        ask_before_generate: this.settings.ask_before_generate,
                        endpoint: this.settings.endpoint,
                        quality: this.settings.quality
                    });
                    this.error = "";
                } while (this.pendingSave);
            } catch (e) {
                this.error = "Could not save image settings: " + (typeof e === "string" ? e : (e?.error || e?.message || "unknown error"));
            } finally {
                this.saving = false;
            }
        }
    };
}


document.addEventListener("alpine:init", () => {
    Alpine.store("modelManager", MODEL_MANAGER_STORE);
});
