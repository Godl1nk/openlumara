# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 11:25 +08:00 harness:Claude
"""Tasks waiting for Pi to finish what it is doing, one line per project; kept over restarts."""

import json
import os
import uuid

from .extensions import PiCoderError

MAX_WAITING = 20


class TaskQueue:
    def __init__(self, path: str):
        self.path = path
        self.projects: dict[str, dict] = {}  # project path -> {"held": why it is paused, "tasks": [...]}
        try:
            with open(path, encoding="utf-8") as handle:
                self.projects = json.load(handle)
        except (OSError, ValueError):
            pass
        self.hold_all("The server was restarted.")

    def ready(self) -> list[str]:
        return [path for path, project in self.projects.items() if not project["held"]]

    def add(self, path: str, task: dict):
        project = self.projects.setdefault(path, {"held": "", "tasks": []})
        if len(project["tasks"]) >= MAX_WAITING:
            raise PiCoderError(f"Only {MAX_WAITING} tasks can wait per project.")
        project["tasks"].append({**task, "id": uuid.uuid4().hex[:10]})
        self._save()

    def remove(self, path: str, task_id: str) -> bool:
        project = self.projects.get(path, {"tasks": []})
        left = [task for task in project["tasks"] if task["id"] != task_id]
        if len(left) == len(project["tasks"]):
            return False
        project["tasks"] = left
        if not left:
            del self.projects[path]
        self._save()
        return True

    def hold(self, path: str, reason: str):
        if path in self.projects:
            self.projects[path]["held"] = reason
            self._save()

    def hold_all(self, reason: str):
        for path in self.projects:
            self.hold(path, reason)

    def forget(self, path: str):
        if self.projects.pop(path, None):
            self._save()

    def _save(self):
        with open(self.path + ".tmp", "w", encoding="utf-8") as handle:
            json.dump(self.projects, handle, ensure_ascii=False)
        os.replace(self.path + ".tmp", self.path)
