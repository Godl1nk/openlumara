function settingsModal() {
    return {
        activeCategory: null,
        activeModule: null,
        activeChannel: null,
        error: null,
        
        expanded: {
            modules: false,
            user_modules: false,
            channels: false,
            user_channels: false
        },

        // groups the user folded, keyed "category::groupName", persisted
        collapsedGroups: {},

        // group auto-opened for the open module; transient, so only one group is ever auto-open
        autoExpandedKey: null,

        groupCollapsedState(cat, label, itemCount) {
            // auto-opened group stays open; else persisted choice; else fold single-item groups
            const key = cat + '::' + label;
            if (key === this.autoExpandedKey) return false;
            if (key in this.collapsedGroups) return !!this.collapsedGroups[key];
            return itemCount === 1;
        },

        isGroupCollapsed(cat, label, itemCount = 0) {
            return this.groupCollapsedState(cat, label, itemCount);
        },

        toggleGroup(cat, label, itemCount = 0) {
            const key = cat + '::' + label;
            const effective = this.groupCollapsedState(cat, label, itemCount);

            // manual click reclaims the group from the auto-expander,
            // otherwise the open module inside keeps forcing it open
            if (this.autoExpandedKey === key) this.autoExpandedKey = null;

            this.collapsedGroups[key] = !effective;
            localStorage.setItem('settingsCollapsedGroups', JSON.stringify(this.collapsedGroups));
        },

        // -- AI GENERATED CODE (Qwen3.8 Flash Next) :: (2026-10-12) status:reviewed
        // syncs sidebar expansion with the open module: auto-open the group
        // holding an enabled module (folding the previous auto-open one), fold
        // back when leaving; leave untouched if the open module isn't enabled
        syncActiveGroup() {
            const cat = this.activeCategory;
            const item = this.activeModule || this.activeChannel;

            if (!['modules', 'user_modules', 'channels', 'user_channels'].includes(cat) || !item) {
                this.autoExpandedKey = null;
                return;
            }

            const catData = Alpine.store('settings').categories[cat];
            if (!catData || !catData.enabled || !catData.enabled.includes(item)) {
                return;
            }

            // resolve via the same getter the sidebar renders with, so keys always match
            const group = Alpine.store('settings').groupedSubItems(cat, true).find(g => g.items.includes(item));
            if (group) {
                this.autoExpandedKey = cat + '::' + group.label;
            }
        },
        
        mobile: window.isMobileViewport(),

        themeFamily: localStorage.getItem('themeFamily') || 'pro-oled',
        themeMode: localStorage.getItem('themeMode') || 'dark',

        fontFamily: localStorage.getItem('fontFamily') || 'default',
        fontSize: localStorage.getItem('fontSize') || '16',
        chatWidth: localStorage.getItem('chatContentWidth') || '100',
        messageWidth: localStorage.getItem('messageMaxWidth') || '60',
        expandReasoning: localStorage.getItem('expandReasoning') || false,

        // localStorage prefs applied live, no save needed
        tokenFadeEnabled: localStorage.getItem('tokenFadeEnabled') !== 'false',
        // start the live processing chain collapsed (localStorage; default off)
        collapseChainDefault: localStorage.getItem('collapseChainDefault') === 'true',
        pinnedPromptsEnabled: localStorage.getItem('pinnedPromptsEnabled') !== 'false',
        frostedGlassEnabled: localStorage.getItem('frostedGlassEnabled') !== 'false',
        // 'Step display mode' dropdown: default | thinking | steps.
        stepDisplayMode: localStorage.getItem('stepDisplayMode') || 'default',
        streamPeekEnabled: localStorage.getItem('streamPeekEnabled') !== 'false',
        streamPeekActiveEnabled: localStorage.getItem('streamPeekActiveEnabled') === 'true',
        tokenFadeMs: localStorage.getItem('tokenFadeMs') || '750',
        autoUpdateCheck: localStorage.getItem('autoUpdateCheck') !== 'false',

        get activeNavCategory() {
            return this.activeModule ? 'modules' : 
                   this.activeChannel ? 'channels' : this.activeCategory;
        },

        async init() {
            this.themeFamily = Alpine.store('theme').family;
            this.themeMode = Alpine.store('theme').mode;

            // -- AI GENERATED CODE (GPT-6.2-Sol) :: 2026-11-23 20:58 +08:00 harness:Codex
            const ui = Alpine.store('ui');
            const aimed = ui.settingsCategory;
            this.activeCategory = aimed || "appearance";
            ui.settingsCategory = null;
            this.$watch('$store.ui.settingsCategory', category => {
                if (!category) return;
                this.switchCategory(category);
                ui.settingsCategory = null;
            });

            // restore which sidebar categories were folded away last time
            try {
                this.collapsedGroups = JSON.parse(localStorage.getItem('settingsCollapsedGroups') || '{}');
            } catch (e) {
                this.collapsedGroups = {};
            }

            this.$watch('activeModule', () => this.syncActiveGroup());
            this.$watch('activeChannel', () => this.syncActiveGroup());
            this.$watch('activeCategory', () => this.syncActiveGroup());

            // always pull fresh settings from the backend on every open
            if (!window.ADMIN_SETTINGS_DISABLED) {
                // -- AI GENERATED CODE (GPT-6.2-Sol) :: 2026-11-25 07:29 +08:00 harness:Codex
                const settings = Alpine.store('settings');
                await settings.load();
                if (this.activeCategory && !settings.categories?.[this.activeCategory] && !settings.error) {
                    this.switchCategory("appearance");
                }

                if (this.autoUpdateCheck) Alpine.store('system').checkForUpdates();
            }
        },

        // called from @resize.window.debounce on the modal root
        checkMobile() {
            const newMobile = window.isMobileViewport();
            if (newMobile !== this.mobile) {
                this.mobile = newMobile;
            }
        },

        // shown when closing with dirty settings, so edits aren't lost by reflex
        showClosePrompt: false,

        async close() {
            if (Alpine.store('settings').hasChanges) {
                this.showClosePrompt = true;
                return;
            }
            await Alpine.store('ui').closeModal();
        },

        async saveAndClose() {
            await Alpine.store('settings').saveSettings();

            const store = Alpine.store('settings');
            if (store.error || store.saveError) return;
            await Alpine.store('ui').closeModal();
        },

        async closeWithoutSaving() {
            this.showClosePrompt = false;
            await Alpine.store('ui').closeModal();
        },

        async switchCategory(cat) {
            this.activeCategory = cat;
            this.activeModule = null;
            this.activeChannel = null;

            for (const key in this.expanded) {
                this.expanded[key] = (cat === key);
            }
        },

        selectItem(item, cat) {
            if (cat.includes('module')) {
                this.activeModule = item;
                this.activeChannel = null;
            } else {
                this.activeChannel = item;
                this.activeModule = null;
            }
        },

        isPerModelSetting(key) {
            return [
                "name", "provider_id", "image_model", "image_provider_id", "image_edit_model", "disabled_models", "model_profiles",
                "temperature", "reasoning_effort", "custom_reasoning_effort"
            ].includes(key);
        },

        updateSetting(settingObj, value) {
            if (Number.isNaN(value)) return;
            settingObj.value = value;
            
            const cat = this.activeCategory;
            const module = this.activeModule || this.activeChannel;
            if (cat && module && (cat.startsWith('modules') || cat.startsWith('user_modules'))) {
                Alpine.store('settings').changedModuleSettings.add(module);
            }
        },

        /**
         * Checks if a setting's dependency is satisfied.
         * @param {string|object} depends - Either a key path string (e.g., "some_field" or "parent.child") for truthy checks,
         *                                  or an object mapping keys to expected values (e.g., {"some_field": true, "other": "value"})
         * @returns {boolean} True if all dependencies are satisfied, or if depends is null/empty
         */
        checkDependency(depends, categoryKey = this.activeCategory) {
            if (!depends) return true;
            
            const settingsStore = Alpine.store('settings');
            const category = settingsStore.categories[categoryKey];
            
            if (!category) return true;
            
            let settings = null;
            
            if (this.activeModule || this.activeChannel) {
                const moduleName = this.activeModule || this.activeChannel;
                settings = category.settings?.[moduleName]?.value;
            } else {
                settings = category.settings;
            }
            
            if (!settings) return true;
            
            if (typeof depends === 'object' && !Array.isArray(depends)) {
                for (const [keyPath, expectedValue] of Object.entries(depends)) {
                    const keys = keyPath.split('.');
                    let currentValue = settings;
                    
                    for (const key of keys) {
                        if (currentValue === undefined || currentValue === null) return false;
                        currentValue = currentValue[key]?.value;
                    }
                    
                    // -- AI GENERATED CODE (Qwen3.8 Flash Next) :: (2026-11-07) harness:openlumara status:reviewed
                    // an array expected value means "any of these values" (e.g. {"mode": ["Pure", "Full System Prompt"]})
                    if (Array.isArray(expectedValue)) {
                        if (!expectedValue.includes(currentValue)) return false;
                    } else if (currentValue !== expectedValue) {
                        return false;
                    }
                }
                return true;
            }
            
            const keys = depends.split('.');
            let currentValue = settings;
            
            for (const key of keys) {
                if (currentValue === undefined || currentValue === null) return false;
                currentValue = currentValue[key]?.value;
            }
            
            return !!currentValue;
        },

        /**
         * Builds a hierarchical structure from flat settings for nested rendering.
         * @returns {Array} Array of {setting, children: []} objects
         */
        getHierarchicalSettings(categoryKey = this.activeCategory) {
            const settingsStore = Alpine.store('settings');
            const category = settingsStore.categories[categoryKey];
            
            if (!category) return [];
            
            let settings = null;

            if (this.activeModule || this.activeChannel) {
                const moduleName = this.activeModule || this.activeChannel;
                settings = category.settings?.[moduleName]?.value;
            } else {
                settings = category.settings;
            }

            if (!settings) return [];

            const hierarchical = [];
            const childrenMap = new Map();
            
            // First pass: identify parents and children
            for (const [key, setting] of Object.entries(settings)) {
                if (setting.unsafe && !settingsStore.showUnsafe) continue;
                
                const depends = setting.depends;
                let parentKey = null;
                
                if (depends) {
                    if (typeof depends === 'string') {
                        parentKey = depends.split('.')[0];
                    } else if (typeof depends === 'object' && !Array.isArray(depends)) {
                        const firstKey = Object.keys(depends)[0];
                        parentKey = firstKey.split('.')[0];
                    }
                }

                if (parentKey && settings[parentKey]) {
                    if (!childrenMap.has(parentKey)) {
                        childrenMap.set(parentKey, []);
                    }
                    childrenMap.get(parentKey).push({ key, setting });
                } else {
                    hierarchical.push({ key, setting, children: [] });
                }
            }
            
            // Second pass: attach children to parents
            for (const [parentKey, children] of childrenMap) {
                const parent = hierarchical.find(h => h.key === parentKey);
                if (parent) {
                    parent.children = children;
                }
            }
            
            return hierarchical;
        },

        async toggleThemeMode(isLight) {
            await Alpine.store('theme').apply(this.themeFamily, isLight ? 'light' : 'dark');
        },

        handleFontChange(font) {
            this.fontFamily = font;
            Alpine.store('theme').setFont(font);
        },
        
        handleFontSize(size) {
            this.fontSize = size;
            localStorage.setItem('fontSize', size);
            document.documentElement.style.setProperty('--font-size-base', `${size}px`);
        },
        
        handleChatWidth(width) {
            this.chatWidth = width;
            localStorage.setItem('chatContentWidth', width);
            document.documentElement.style.setProperty('--chat-content-width', `${width}%`);
        },

        handleTokenFadeToggle() {
            this.tokenFadeEnabled = !this.tokenFadeEnabled;
            localStorage.setItem('tokenFadeEnabled', this.tokenFadeEnabled);
        },

        handleCollapseChainToggle() {
            this.collapseChainDefault = !this.collapseChainDefault;
            localStorage.setItem('collapseChainDefault', this.collapseChainDefault);
        },

        handleFrostedGlassToggle() {
            this.frostedGlassEnabled = !this.frostedGlassEnabled;
            localStorage.setItem('frostedGlassEnabled', this.frostedGlassEnabled);
            document.body.classList.toggle('no-frosted', !this.frostedGlassEnabled);
        },

        handlePinnedPromptsToggle() {
            this.pinnedPromptsEnabled = !this.pinnedPromptsEnabled;
            localStorage.setItem('pinnedPromptsEnabled', this.pinnedPromptsEnabled);

            if (this.pinnedPromptsEnabled) Alpine.store('chat').recomputePromptPin();
            else Alpine.store('chat').clearPromptPin();
        },

        handleStepDisplayModeChange(mode) {
            this.stepDisplayMode = mode;
            localStorage.setItem('stepDisplayMode', mode);
        },

        handleStreamPeekToggle() {
            this.streamPeekEnabled = !this.streamPeekEnabled;
            localStorage.setItem('streamPeekEnabled', this.streamPeekEnabled);
            Alpine.store('stream').peekEnabled = this.streamPeekEnabled;
        },

        handleStreamPeekActiveToggle() {
            this.streamPeekActiveEnabled = !this.streamPeekActiveEnabled;
            localStorage.setItem('streamPeekActiveEnabled', this.streamPeekActiveEnabled);
            Alpine.store('stream').activePeekEnabled = this.streamPeekActiveEnabled;
        },

        handleAutoUpdateCheckToggle() {
            this.autoUpdateCheck = !this.autoUpdateCheck;
            localStorage.setItem('autoUpdateCheck', this.autoUpdateCheck);

            if (this.autoUpdateCheck) Alpine.store('system').checkForUpdates();
        },

        handleTokenFadeSpeed(ms) {
            this.tokenFadeMs = ms;
            localStorage.setItem('tokenFadeMs', ms);
            document.documentElement.style.setProperty('--token-fade-duration', `${ms}ms`);
        },
        
        handleMessageWidth(width) {
            this.messageWidth = width;
            localStorage.setItem('messageMaxWidth', width);
            document.documentElement.style.setProperty('--message-max-width', `${width}%`);
        },
        
        async selectThemeFamily(family) {
            this.themeFamily = family;
            await Alpine.store('theme').loadThemeFamily(family);
            Alpine.store('theme').apply(family, this.themeMode);
        },
        
        getThemeFamilies() {
            return Alpine.store('theme').getFamilies();
        },

        getThemeGroups() {
            return Alpine.store('theme').getGroupNames();
        },

        getThemeGroupName(groupKey) {
            return Alpine.store('theme').getGroupName(groupKey);
        },

        getThemePreviewStyle(family) {
            const themeData = Alpine.store('theme').themeCache[family];
            if (!themeData) return '';
            const colors = themeData[this.themeMode] || themeData['dark'];
            const bg = colors['--bg-primary'] || '#000';
            const accent = colors['--accent'] || '#fff';
            return `background: linear-gradient(135deg, ${bg} 50%, ${accent} 50%);`;
        },

        formatThemeName(family) {
            const parts = family.split('-');
            const displayName = parts.length > 1 ? parts.slice(1).join(' ') : parts[0];
            return displayName.charAt(0).toUpperCase() + displayName.slice(1);
        },

        themeHasMode(mode) {
            const themeData = Alpine.store('theme').themeCache[this.themeFamily];
            if (!themeData) return true; // Assume available if not loaded yet
            return !!themeData[mode];
        }
    };
}
