import core
import re

class ui(core.module.Module):
    """Lets your AI call tools that lets it ask you questions and do various other UI-related things. channel-agnostic, each channel can implement its own UI for these tools"""

    # this module marks the moment where i suddenly realized how i could
    # extend channels with new on_whatever() event hooks
    # without having to hardcode them into core/channel.py

    category = "core"

    settings = {
        "enable_questions": {
            "description": "Whether to let your AI ask you questions mid-session using a tool",
            "default": True
        },
        "enable_forms": {
            "description": "Whether to let your AI pop up forms and wizards",
            "default": True
        }
    }

    # -- AI GENERATED CODE (GPT-6) :: 2026-11-30 19:01 +08:00 harness:Codex
    async def on_ready(self):
        self.disabled_tools[:] = [tool for tool in self.disabled_tools if tool not in ("ask", "form", "wizard")]
        if not self.config.get("enable_questions"):
            self.disabled_tools.append("ask")
        if not self.config.get("enable_forms"):
            self.disabled_tools.extend(["form", "wizard"])

    @core.module.tool(bypass_timeout=True)
    async def ask(self, question: str, options: list = None, multiple_choice: bool = False):
        """
        Pops up interactive question prompt to the user. If planning to ask many questions, use either wizard or form instead. Use to gather user preferences or requirements, clarify ambiguous instructions, get decisions on implementation choices, or offer choices to user about direction to take. In addition to choices, will always let the user type a freeform answer.

        Args:
            question: Question as string
            options: List of strings. Can leave blank to offer only freeform input.
            multiple_choice: Determines if allow selecting multiple choices
        """
        if not hasattr(self.channel, "on_ask"):
            return "This channel does not have an on_ask() method implemented. Ask the user your question manually."

        # filter out any empty options
        options = list(dict.fromkeys(opt.strip() for opt in (options or []) if isinstance(opt, str) and opt.strip()))

        return await core.async_run_method(self.channel, "on_ask", question=question, options=options, multiple_choice=multiple_choice)

    @core.module.tool
    async def check_if_user_present(self):
        """Checks if user is present. Use to determine whether user should be prompted, or if not present, continue autonomously."""
        if not hasattr(self.channel, "on_idle_check"):
            # if the channel doesnt support idle checking, just pretend the user is present
            return True

        return await core.async_run_method(self.channel, "on_idle_check")

    @core.module.tool(bypass_timeout=True)
    async def confirm(self, prompt: str):
        """Asks user for explicit yes/no confirmation. Always use before dangerous or irreversible action."""
        if not hasattr(self.channel, "on_confirm"):
            return "This channel does not have an on_confirm() method implemented. Ask the user for confirmation manually."

        approved = await core.async_run_method(self.channel, "on_confirm", prompt)
        return "approved" if approved else "rejected"

    @core.module.tool(bypass_timeout=True)
    async def form(self, title: str, fields: list, description: str = ""):
        """Pops up multi-field form to user. Use for short forms that cover basic questions. Use wizard for more advanced forms. Each field is a dict: {name, label, type: text|textarea|number|select|radio|multiselect|checkbox|date|time|slider, required?, default?, placeholder?, description? (hint under field), options? (for select/radio/multiselect), min/max/step? (for number/slider)}."""
        if not hasattr(self.channel, "on_form"):
            return "This channel does not have an on_form() method implemented. Ask the user your questions manually."

        return await core.async_run_method(self.channel, "on_form", title=title, description=description, fields=fields)

    @core.module.tool(bypass_timeout=True)
    async def wizard(self, title: str, steps: list):
        """
        Pops up multi-step guided flow (wizard) with back/next navigation. Use for long forms, step-by-step setup, setting up a new project, creation forms, project planning, etc.

        Args:
            title: Heading shown on top of the wizard
            steps: Ordered list of step definitions, each a dict with: title (a short name WITHOUT numbering - the UI numbers the steps itself), question, fields (list of form fields, same dict format as ui_form's fields).
        """
        if not hasattr(self.channel, "on_wizard"):
            return "This channel does not have an on_wizard() method implemented. Ask the user your questions manually."

        cleaned_steps = []
        for step in steps:
            if isinstance(step, dict) and isinstance(step.get("title"), str):
                cleaned = re.sub(r"^\s*(step\s*)?\d+\s*[.)::\-–]\s*", "", step["title"], flags=re.IGNORECASE).strip()
                step = {**step, "title": cleaned or step["title"]}
            cleaned_steps.append(step)

        return await core.async_run_method(self.channel, "on_wizard", title=title, steps=cleaned_steps)
