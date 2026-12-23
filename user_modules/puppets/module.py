# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 22:00 +08:00 harness:Claude
"""A little puppet on the message box. Everything it does lives in webui/, see README.md."""

import re
from pathlib import Path

import core

PUPPET_SCRIPTS = Path(__file__).parent / "webui" / "assets" / "js" / "puppets"


def list_puppets() -> dict[str, str]:
    """The name of every puppet and how the settings call it."""
    puppets = {}
    for script in sorted(PUPPET_SCRIPTS.glob("*.js")):
        name = re.sub(r"_v\d+$", "", script.stem)
        about = re.search(r'about: "(.+)"', script.read_text(encoding="utf-8"))
        puppets[name] = f"{name.title()}, {about[1]}" if about else name.title()
    return puppets


class Puppets(core.module.Module):
    """A little puppet that lives on the message box, reacts to the chat and can be played with. Refresh the page after changing its settings, or type "hey mochi" in the message box to call another one."""

    category = "utilities"
    settings = {
        "puppet": {
            "type": "select",
            "options": list_puppets() | {"daily": "A different one every day", "none": "No puppet"},
            "default": "clawd",
        },
        "roams": {
            "default": True,
            "description": "Let the puppet leave the message box when nothing is going on: climb the sidebar icons, hang from the header, sit on your messages, or fly around if it can. It never blocks a click.",
        },
        "talks": {
            "default": True,
            "description": "Let the puppet say things in small speech bubbles. The lines are fixed, no AI is used.",
        },
    }
