// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 21:00 +08:00 harness:Claude
// Which puppet is on the message box, and the box in the settings where you can look at them all.
(() => {
    const CALLED_KEY = "puppetCalled";
    const settings = window.puppetSettings ?? {};
    let onBox = null;

    // the puppet behind a choice in the settings, if there is one
    function nameFor(choice) {
        const names = Object.keys(window.puppets ?? {}).sort();
        const wanted = choice === "daily" ? names[new Date().getDate() % names.length] : choice;
        return names.find(name => name === wanted);
    }

    // who you called with "hey mochi"; stays until the settings ask for another one
    function calledUp() {
        const [instead, called] = (localStorage.getItem(CALLED_KEY) ?? "").split(">");
        return instead === nameFor(settings.puppet) && called !== instead ? nameFor(called) : undefined;
    }

    function showUp() {
        const name = calledUp() ?? nameFor(settings.puppet);
        if (name && onBox) return onBox.swap(name);
        onBox?.leave();
        onBox = name ? bringPuppet(name, {
            settings, call, findFloor: () => document.querySelector("#chat-window #input .input-wrapper"),
        }) : null;
    }

    function call(name) {
        localStorage.setItem(CALLED_KEY, `${nameFor(settings.puppet)}>${name}`);
        showUp();
    }

    function sendBack() {
        localStorage.removeItem(CALLED_KEY);
        showUp();
    }

    document.addEventListener("alpine:initialized", () => {
        showUp();
        // what you save counts at once
        const saved = () => Alpine.store("settings").originalCategories.user_modules?.settings?.puppets?.value;
        Alpine.watch(saved, now => {
            if (!now) return;
            const before = settings.puppet;
            for (const name in now) settings[name] = now[name].value;
            if (settings.puppet !== before) sendBack();
        });
    }, { once: true });

    document.addEventListener("alpine:init", () => Alpine.data("puppetPreview", () => {
        const manner = { roams: false };
        let puppet = null;
        return {
            shown: null,
            tricks: [],
            called: calledUp(),
            instead: nameFor(settings.puppet),
            get form() { return Alpine.store("settings").categories.user_modules.settings.puppets.value; },

            // it comes in at the end of the page: put it above the settings
            init() {
                this.$nextTick(() => document.querySelector(".module-drilldown .section-desc").after(this.$el));
            },

            title(choice) {
                if (!this.shown) return "No puppet";
                const name = this.shown[0].toUpperCase() + this.shown.slice(1);
                return choice === "daily" ? `A different one every day. Today: ${name}` : name;
            },

            // the choice before or after this one
            next({ options, value }, step) {
                const choices = Object.keys(options);
                return choices.at((choices.indexOf(value) + step) % choices.length);
            },

            show(form) {
                manner.talks = form.talks.value;
                const name = nameFor(form.puppet.value);
                if (name === this.shown) return;
                this.shown = name;
                if (!name) puppet?.leave();
                else if (puppet) puppet.swap(name);
                else puppet = bringPuppet(name, { settings: manner, findFloor: () => this.$refs.floor, preview: true });
                this.tricks = name ? puppet.tricks(name) : [];
                if (!name) puppet = null;
            },

            play: move => puppet.act(move),

            sendBack() {
                this.called = undefined;
                sendBack();
            },

            destroy() {
                puppet?.remove();
            },
        };
    }));
})();
