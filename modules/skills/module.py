import core
import os
import re
import yaml

class Skills(core.module.Module):
    """
    Lets your AI use, create, and edit Skill files, as made popular by other harnesses. Use with either the shell module (which is sandboxed) or modules like the HTTP module (to replace `curl`) and custom user modules.
    """

    category = "core"

    settings = {
        "folder": {
            "description": "The folder that contains skills.\n\n**NOTE**:\n\n*When using skills made for other harnesses with openlumara, keep in mind that many of them will want to use an unrestricted host-level shell - which is highly insecure and unsafe.*\n\n*For most of these skills, you will want to use the `shell` module, which is a very tightly sandboxed docker shell.*\n\n*But in some cases, you may need host-level access. In those cases, please (vibe)code a custom usermodule for openlumara that gives your AI the tools to do the thing(s) you want, without giving your AI a full host-level shell.*\n\n*Otherwise, you're compromising the security I worked so hard to achieve in openlumara.*\n\n~ Rose22",
            "default": "skills"
        },
        "insert_system_prompt": {
            "description": "Injects the names of all skills into the system prompt, so your AI knows which skills exist and can load one when a task matches. Only the names are listed, to keep context small.",
            "default": True
        },
    }

    async def on_ready(self):
        # in-memory index of skills
        self.index = {}

        if self.config.get("folder"):
            os.makedirs(self._root_path(), exist_ok=True)

        self._scan()

    # -------------------------
    #   SCANNING / PARSING
    # -------------------------

    def _root_path(self):
        return self.manager.module_manager.skills_root()

    def _parse_frontmatter(self, text):
        """splits a SKILL.md into (frontmatter dict or None, body). frontmatter is a yaml block between the first pair of --- lines."""
        stripped = text.lstrip()
        if not stripped.startswith("---"):
            return None, text

        # find last line of frontmatter
        lines = stripped.splitlines()
        end = None
        for i in range(1, len(lines)):
            if lines[i].strip() in ("---", "..."):
                end = i
                break
        if end is None:
            return None, text

        # and parse the full frontmatter block
        try:
            meta = yaml.safe_load("\n".join(lines[1:end]))
        except Exception:
            return None, "\n".join(lines[end + 1:])

        if not isinstance(meta, dict):
            return None, "\n".join(lines[end + 1:])

        return meta, "\n".join(lines[end + 1:])

    def _scan(self):
        self.index = {}

        if not self.config.get("folder"):
            return

        root = self._root_path()
        if os.path.isdir(root):
            for entry in sorted(core.sandbox_listdir(root)):
                skill_path = os.path.join(root, entry)
                if not os.path.isdir(skill_path):
                    continue

                skill_file = os.path.join(skill_path, "SKILL.md")
                if not os.path.isfile(skill_file):
                    continue

                # the skill is whatever folder holds a SKILL.md. the name comes from
                # the frontmatter if present, otherwise the folder name is used.
                name = entry
                try:
                    meta, _ = self._parse_frontmatter(self._read_skill(skill_path))
                    if meta and meta.get("name"):
                        name = str(meta["name"])
                except Exception:
                    pass

                if name not in self.index:
                    self.index[name] = skill_path

        self.log(self.name, f"scanned: {len(self.index)} skill(s) loaded")

    def _load_body(self, name):
        """reads a skill's SKILL.md and returns (body, error)."""
        skill_path = self.index.get(name)

        if skill_path is None:
            return None, "not found"
        try:
            _, body = self._parse_frontmatter(self._read_skill(skill_path))
            return body.strip(), None
        except Exception as e:
            return None, str(e)

    def _folder_for(self, name):
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        if slug:
            return slug
        return "skill-" + str(abs(hash(name)) % 100000)

    # -- AI GENERATED CODE (GPT-6.2-Astra) :: 2026-11-30 07:57 +08:00 harness:Codex
    def _open_skill(self, skill_path, flags):
        root = self._root_path()
        # An explicit relative path also addresses a skill named after the root folder.
        rel = os.path.join(".", os.path.relpath(skill_path, root), "SKILL.md")
        return core.sandbox_open(root, rel, flags, 0o644)

    def _read_skill(self, skill_path):
        with os.fdopen(self._open_skill(skill_path, os.O_RDONLY), "r", encoding="utf-8") as f:
            return f.read()

    def _write_skill(self, skill_path, meta, body, *, create=False):
        frontmatter = yaml.safe_dump(meta, sort_keys=False, allow_unicode=True)
        data = ("---\n" + frontmatter + "---\n\n" + body.strip() + "\n").encode("utf-8")
        flags = os.O_CREAT | os.O_EXCL if create else os.O_TRUNC
        with os.fdopen(self._open_skill(skill_path, os.O_WRONLY | flags), "wb") as f:
            f.write(data)

    # -------------------------
    #   PROMPTS
    # -------------------------

    async def on_system_prompt(self):
        if not self.config.get("insert_system_prompt") or not self.index:
            return None

        return ", ".join(self.index.keys())

    # -------------------------
    #   AI TOOLS
    # -------------------------

    @core.module.tool
    async def use(self, name: str):
        """uses skill listed in system prompt, returns instructions to follow"""
        if name not in self.index:
            available = ", ".join(self.index.keys()) if self.index else "none installed"
            return self.result(f"No skill named '{name}'. Available skills: {available}", success=False)

        body, error = self._load_body(name)
        if error:
            return self.result(f"Could not read skill '{name}': {error}", success=False)

        return self.result(body)

    @core.module.tool
    async def create(self, name: str, content: str, description: str = ""):
        """creates a new skill and makes it immediately usable

        Args:
            name: the skill's name, e.g. "data-viz"
            content: the skill instructions (the SKILL.md body)
            description: optional short note on what the skill does
        """
        if not self.config.get("folder"):
            return self.result("No skills folder is configured, so skills cannot be created.", success=False)

        name = name.strip()
        if not name or not content.strip():
            return self.result("Provide a skill name and instructions.", success=False)
        if name in self.index:
            return self.result(f"A skill named '{name}' already exists. Use edit to change it.", success=False)

        root = self._root_path()
        folder = self._folder_for(name)
        meta = {"name": name}
        if description:
            meta["description"] = description
        try:
            skill_path = core.sandbox_path(root, folder)
            os.makedirs(skill_path, exist_ok=True)
            self._write_skill(skill_path, meta, content, create=True)
        except FileExistsError:
            return self.result(f"A skill already lives in the folder for '{name}'. Give it a different name.", success=False)
        except Exception as e:
            return self.result(f"Could not create skill '{name}': {e}", success=False)

        self._scan()
        return self.result(f"Created skill '{name}'. Use it like any other skill.", success=True)

    @core.module.tool
    async def edit(self, name: str, content: str = "", description: str = ""):
        """edits an existing skill's instructions and/or description. omitted fields are left unchanged

        Args:
            name: the skill's name
            content: new full instructions for the skill. Leave empty to keep the current ones.
            description: new short note on what the skill does. Leave empty to keep the current one.
        """
        skill_path = self.index.get(name)
        if skill_path is None:
            available = ", ".join(self.index.keys()) if self.index else "none installed"
            return self.result(f"No skill named '{name}'. Available skills: {available}", success=False)

        try:
            meta, body = self._parse_frontmatter(self._read_skill(skill_path))
        except Exception as e:
            return self.result(f"Could not read skill '{name}': {e}", success=False)

        if meta is None:
            meta = {"name": name}

        new_body = content.strip() if content else body.strip()
        if description:
            meta["description"] = description

        try:
            self._write_skill(skill_path, meta, new_body)
        except Exception as e:
            return self.result(f"Could not write skill '{name}': {e}", success=False)

        self._scan()
        return self.result(f"Updated skill '{name}'.", success=True)

    # -------------------------
    #   USER-FACING COMMANDS
    # -------------------------

    @core.module.command("skills", help={
        "reload": "Reloads skills from disk. Use when you have added new skills"
    })
    async def skills(self, args):
        """Lists all installed skills"""

        if args and args[0] == "reload":
            self._scan()
            return f"Skills reloaded ({len(self.index)} loaded)"

        if not self.index:
            return "No skills installed. Add skills, then use `/skills reload` or restart Aegis."

        lines = [f"Installed skills ({len(self.index)}):"]
        for name in self.index.keys():
            lines.append(f"  {name}")
        return "\n".join(lines)

    @core.module.command("skill", help={
        "name": "Loads the instructions of the named skill into the conversation"
    })
    async def skill_command(self, args: list):
        if not args:
            return "Please provide a skill to load"

        name = args[0]
        body, error = self._load_body(name)
        if error == "not found":
            available = ", ".join(self.index.keys()) if self.index else "none installed"
            return f"No skill named '{name}'. Available skills: {available}"
        elif error:
            return f"Could not read skill '{name}': {error}"

        return f"[Skill '{name}' loaded - follow these instructions]\n{body}"
