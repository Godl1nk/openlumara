# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 10:30 +08:00 harness:Claude
"""A little puppet on the message box. Everything it does lives in webui/, see README.md."""

import re
from pathlib import Path

import core

PUPPET_SCRIPTS = Path(__file__).parent / "webui" / "assets" / "js" / "puppets"
PUPPET_NAMES = sorted(re.sub(r"_v\d+$", "", script.stem) for script in PUPPET_SCRIPTS.glob("*.js"))


class Puppets(core.module.Module):
    """A little puppet that lives on the message box, reacts to the chat and can be played with. Refresh the page after changing its settings."""

    category = "utilities"
    settings = {
        "puppet": {
            "type": "select",
            "options": {name: f"Show {name.title()}" for name in PUPPET_NAMES} | {"none": "No puppet"},
            "default": "clawd",
        },
        "roams": {
            "default": True,
            "description": "Let the puppet leave the message box when nothing is going on: climb the sidebar icons, hang from the header, sit on your messages. It never blocks a click.",
        },
        "talks": {
            "default": True,
            "description": "Let the puppet say things in small speech bubbles. The lines are fixed, no AI is used.",
        },
    }
