import core
import os
import sys
import asyncio
import subprocess
import tempfile

class HostShell(core.module.Module):
    """Lets your AI run shell commands with full access to your host system. It's recommended to use the normal shell module instead, that one is sandboxed. Enable this at your own risk!"""

    unsafe = True
    category = "dangerous"

    settings = {
        "enable_confirmation": {
            "description": "Whether to ask for confirmation before running any commands in the host shell. Recommended!",
            "default": True
        }
    }

    @core.module.tool(bypass_timeout=True)
    async def exec(self, cmd: str):
        """Executes commands in an unsandboxed shell. Prefer sandboxed shell if available."""
        if self.config.get("enable_confirmation"):
            if await core.async_run_method(self.channel, "on_confirm", f"Run `{cmd}`?") is not True:
                return "User rejected the command."

        # run the command in a seperate thread to avoid blocking the entire harness process
        # -- AI GENERATED CODE (GPT-6) :: 2026-12-02 07:46 +08:00 harness:Codex
        timeout = float(core.config.get("core", "tool_timeout", default=10.0))
        try:
            result = await asyncio.to_thread(subprocess.run, cmd, capture_output=True, shell=True, text=True,
                                             stdin=subprocess.DEVNULL, start_new_session=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return self.result(f"Tool timed out after {timeout}s", success=False)
        return self.result({
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip(),
            "exit_code": result.returncode
        })

    @core.module.command("shell", help={
        "": "unsafe shell module active. EXTREMELY INSECURE AND UNSAFE.",
        "<cmd>": "runs a command in your system's shell"
    })
    async def cmd_exec(self, args):
        try:
            result = await self.exec(" ".join(args))
        except Exception as e:
            return f"error while running shell command: {e}"

        if isinstance(result, str):
            return result
        content = result.get("content")
        if not isinstance(content, dict):
            return content

        stdout = content.get("stdout") if content else ""
        stderr = content.get("stderr") if content else ""

        output = ""
        if stdout:
            output += stdout
        if stderr:
            output += "\n" + stderr

        return output if output else "BLANK"
