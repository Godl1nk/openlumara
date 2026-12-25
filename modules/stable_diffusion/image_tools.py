# -- AI GENERATED CODE (GPT-6) :: 2026-11-21 18:19:00 +08:00 harness:Codex
import asyncio
import os
import time
import base64
import urllib.parse
from pathlib import Path

import aiohttp
import fastapi
from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageEnhance

import core
import channels.webui.api as webui

FILTERS = {
    "grayscale": ImageOps.grayscale,
    "blur": lambda image: image.filter(ImageFilter.GaussianBlur(radius=3)),
    "sharpen": lambda image: image.filter(ImageFilter.SHARPEN),
    "contour": lambda image: image.filter(ImageFilter.CONTOUR),
    "edge_enhance": lambda image: image.filter(ImageFilter.EDGE_ENHANCE_MORE),
    "invert": lambda image: ImageOps.invert(image.convert("RGB")),
    "brightness_boost": lambda image: ImageEnhance.Brightness(image).enhance(1.4),
    "contrast_boost": lambda image: ImageEnhance.Contrast(image).enhance(1.4),
}
TEXT_COLORS = {"white": (255, 255, 255), "black": (0, 0, 0), "yellow": (255, 220, 0), "red": (255, 60, 60), "cyan": (0, 220, 255)}


class ImageTools:
    """Provider generation, editing and historical image links for Stable Diffusion."""

    edit_tools = {"add_text", "resize", "crop", "rotate", "flip", "apply_filter", "convert_format"}
    media_types = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                   ".webp": "image/webp", ".bmp": "image/bmp", ".gif": "image/gif"}

    def _prepare_image_tools(self):
        os.makedirs(self._get_output_dir(), exist_ok=True)
        disabled = set()
        if self.config.get("enabled") is False:
            disabled.update(self.edit_tools)
        if self.config.get("enabled") is False or self._generation_disabled():
            disabled.add("generate_image")
        self.disabled_tools[:] = sorted(disabled)

    def _generation_disabled(self):
        return self.config.get("generation") == "disabled"

    def _get_output_dir(self) -> str:
        # an absolute path stays as it is
        return os.path.join(core.get_path(sandbox=False), self.config.get("output_directory") or "data/images")

    def _view_url(self, path: str) -> str:
        """Web URL that serves an image saved in the output directory."""
        return f"/api/ext/stable_diffusion/view?file={urllib.parse.quote(os.path.basename(path))}"

    async def _refresh_gallery(self):
        websockets = getattr(self.channel, "websocket_manager", None)
        if websockets is not None:
            await websockets.broadcast({"type": "sd_gallery_refresh"})

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 18:20 +08:00 harness:Claude
    async def _edit_image(self, image_path, output_path, action, label, suffix, edit):
        """runs edit(image) on a copy, once the user agrees"""
        source = self._safe_image_path(image_path)
        if not os.path.isfile(source):
            return self.result(f"File not found: {image_path}", success=False)
        refusal = await self.authorize_image_action("Image edit requested:", f"{label} ({image_path})")
        if refusal:
            return self.result(refusal, success=False)
        output = self._safe_image_path(output_path or os.path.join(self._get_output_dir(), Path(source).stem + suffix))
        if not output:
            return self.result("Output path must be inside the project or image output directory.", success=False)

        def run():
            with Image.open(source) as image:
                edited = edit(image)
                if output.lower().endswith((".jpg", ".jpeg")) and edited.mode not in ("RGB", "L"):
                    edited = edited.convert("RGB")
                edited.save(output)
                return f"{edited.width}x{edited.height}"

        try:
            dimensions = await asyncio.to_thread(run)
        except Exception as error:
            return self.result(f"{action} failed: {core.detail_error(error)}", success=False)

        payload = {"action": action, "source": source, "output": output, "dimensions": dimensions}
        if Path(output).parent == Path(self._get_output_dir()).resolve():
            # the AI pastes this into its reply: a file path would show as a broken image
            url = self._view_url(output)
            payload.update(url=url, markdown=f"![{label}]({url})")
            await self._refresh_gallery()
        return self.result(payload)

    def _provider_for_endpoint(self, endpoint: str, providers=None):
        """Resolve provider ID or an unambiguous legacy display name."""
        endpoint = str(endpoint or "").strip()
        if not endpoint or endpoint.lower() == "auto":
            return None
        if providers is None:
            providers = self.manager.API.get_providers()
        for provider in providers:
            if provider["id"] == endpoint:
                return provider if provider.get("enabled", True) else None
        matches = [provider for provider in providers if provider.get("enabled", True) and provider.get("name") == endpoint]
        return matches[0] if len(matches) == 1 else None

    async def authorize_image_action(self, action: str, detail: str = ""):
        """Return a refusal reason or None before an AI image operation."""
        if self.config.get("enabled") is False:
            return "AI image generation and editing are disabled in Stable Diffusion."
        if not self.config.get("ask_before_generate"):
            return None

        # -- AI GENERATED CODE (GPT-6.2-Astra) :: 2026-11-30 13:31 +08:00 harness:Codex
        if not callable(getattr(self.channel, "on_confirm", None)):
            return "Image approval requires a channel with confirmation support, such as WebUI or CLI."

        prompt = f"{action}\n{detail}" if detail else action
        timeout = float(self.config.get("approval_timeout") or 60)
        tool_timeout = float(core.config.get("core", "tool_timeout", default=30))
        if tool_timeout > 0:
            timeout = min(timeout, tool_timeout - min(2, tool_timeout / 2))
        try:
            async with asyncio.timeout(timeout):
                approved = await core.async_run_method(self.channel, "on_confirm", prompt)
        except TimeoutError:
            return "Image approval timed out."
        if approved is not True:
            return "Image action cancelled."
        return None


    def _safe_image_path(self, image_path: str) -> str:
        """Full path when it is inside the project or the image output folder, else empty."""
        folders = [Path(self._get_output_dir()).resolve(), Path(core.get_path()).resolve()]
        paths = [(folder / image_path).resolve() for folder in folders]
        path = next((path for path in paths if path.exists()), paths[0])
        return str(path) if any(path.is_relative_to(folder) for folder in folders) else ""

    # -- AI GENERATED CODE (GPT-6.2-Sol) :: 2026-11-24 08:07 +08:00 harness:Codex
    def _configured_image_provider(self, providers=None):
        endpoint = str(self.config.get("endpoint") or "auto").strip()
        if not endpoint or endpoint.lower() == "auto":
            return None
        provider = self._provider_for_endpoint(endpoint, providers)
        if not provider:
            raise RuntimeError("Image endpoint override is unavailable or ambiguous. Check the Stable Diffusion settings.")
        return provider

    def _selected_image_endpoint(self, provider=None):
        provider = provider or self._configured_image_provider() or self.manager.API.get_image_model_provider()[0]
        endpoint = provider or {"url": core.config.get("api", "url"), "key": core.config.get("api", "key")}
        if not endpoint.get("url"):
            raise RuntimeError("Selected image provider has no endpoint URL.")
        return endpoint["url"].rstrip("/"), endpoint.get("key")

    # -- AI GENERATED CODE (GPT-6.2-Sol) :: 2026-11-23 21:06 +08:00 harness:Codex
    def _selected_provider_resolution(self, width, height, model=''):
        model = (model or self.manager.API.get_image_model()).lower()
        if model == "dall-e-2":
            side = min((256, 512, 1024), key=lambda size: abs(size - max(width, height)))
            return side, side
        if model == "dall-e-3" or model.startswith("gpt-image-1"):
            long_side = 1792 if model == "dall-e-3" else 1536
            if width == height:
                return 1024, 1024
            return (long_side, 1024) if width > height else (1024, long_side)
        return width, height

    async def _generate_selected_provider(self, prompt: str, size: str, model='', provider=None):
        """Calls the selected OpenAI-compatible image endpoint."""
        api_url, api_key = self._selected_image_endpoint(provider)
        model = model or self.manager.API.get_image_model()
        endpoint = f"{api_url}/images/generations"
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        payload = {
            "model": model,
            "prompt": prompt,
            "n": 1,
            "size": size
        }
        if not model.lower().startswith("gpt-image-"):
            payload["response_format"] = "b64_json"
        if model == "dall-e-3":
            quality = str(self.config.get("quality") or "high").lower()
            payload["quality"] = "hd" if quality in ("high", "hd") else "standard"

        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-04 19:03 +08:00 harness:Antigravity
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=300), trust_env=True) as session:
            async with session.post(endpoint, json=payload, headers=headers) as response:
                if response.status != 200:
                    detail = (await response.content.read(2048)).decode(errors="replace")
                    raise RuntimeError(f"Image API returned HTTP {response.status}: {detail}")
                data = await response.json(content_type=None)

            items = data.get("data", [])
            if not items:
                raise RuntimeError("No image data returned from image API")

            first_item = items[0]
            if first_item.get("b64_json"):
                return base64.b64decode(first_item["b64_json"])
            if first_item.get("url"):
                img_url = str(first_item["url"])
                if urllib.parse.urlparse(img_url).scheme not in ("http", "https"):
                    raise RuntimeError("Image API returned a non-http(s) image URL")
                limit = 50 * 1024 * 1024
                async with session.get(img_url, allow_redirects=False) as image_response:
                    if image_response.status != 200:
                        raise RuntimeError(f"Failed to download image URL: {image_response.status}")
                    try:
                        await image_response.content.readexactly(limit + 1)
                    except asyncio.IncompleteReadError as image:
                        return image.partial
                    raise RuntimeError("Image download exceeded the 50 MB limit")
            raise RuntimeError("Unrecognized response payload structure")

    # =========================================================================
    # AI Tools - Local Image Manipulation (Pillow)
    # =========================================================================

    @core.module.tool
    async def add_text(self, image_path: str, text: str, position: str = "bottom", color: str = "white", output_path: str = ""):
        """
        Draws a text banner or caption onto an image (for watermarks, titles, labels, or memes).

        Args:
            image_path: Path to the image file.
            text: Caption or label text to overlay.
            position: "bottom", "top", or "center".
            color: "white", "black", "yellow", "red", "cyan".
            output_path: Optional destination path.
        """
        def edit(image):
            image = image.convert("RGB")
            draw = ImageDraw.Draw(image)
            y = {"top": 20, "center": image.height // 2 - 15}.get(position.lower().strip(), image.height - 45)
            draw.rectangle([(0, y - 6), (image.width, y + 26)], fill=(0, 0, 0))
            draw.text((20, y), text[:100], fill=TEXT_COLORS.get(color.lower().strip(), TEXT_COLORS["white"]))
            return image

        return await self._edit_image(image_path, output_path, "add_text", "add text", "_caption" + Path(image_path).suffix, edit)

    @core.module.tool
    async def resize(self, image_path: str, width: int, height: int, output_path: str = ""):
        """
        Resizes an image to specified width and height using high-quality Lanczos resampling.

        Args:
            image_path: Path to the image file to resize.
            width: New width in pixels.
            height: New height in pixels.
            output_path: Optional destination path. If omitted, saves as a new image in output_directory.
        """
        width, height = max(1, int(width)), max(1, int(height))
        return await self._edit_image(
            image_path, output_path, "resize", f"resize to {width}x{height}", f"_resize_{width}x{height}{Path(image_path).suffix}",
            lambda image: image.resize((width, height), Image.Resampling.LANCZOS))

    @core.module.tool
    async def crop(self, image_path: str, left: int, top: int, right: int, bottom: int, output_path: str = ""):
        """
        Crops an image rectangle defined by (left, top, right, bottom) pixel coordinates.

        Args:
            image_path: Path to the image file.
            left: Left boundary pixel coordinate.
            top: Top boundary pixel coordinate.
            right: Right boundary pixel coordinate.
            bottom: Bottom boundary pixel coordinate.
            output_path: Optional destination path.
        """
        if right <= left or bottom <= top:
            return self.result("Invalid crop coordinates: right must be > left, and bottom must be > top.", success=False)

        def edit(image):
            start_x, start_y = max(0, min(int(left), image.width - 1)), max(0, min(int(top), image.height - 1))
            return image.crop((start_x, start_y,
                               max(start_x + 1, min(int(right), image.width)),
                               max(start_y + 1, min(int(bottom), image.height))))

        return await self._edit_image(image_path, output_path, "crop", "crop", "_crop" + Path(image_path).suffix, edit)

    @core.module.tool
    async def rotate(self, image_path: str, angle: float, expand: bool = True, output_path: str = ""):
        """
        Rotates an image counter-clockwise by a given number of degrees.

        Args:
            image_path: Path to the image file.
            angle: Rotation angle in degrees (e.g. 90, 180, 270, 45).
            expand: If True, expands the output image to fit the entire rotated shape without clipping.
            output_path: Optional destination path.
        """
        return await self._edit_image(
            image_path, output_path, "rotate", f"rotate by {angle} degrees", f"_rot_{int(angle)}{Path(image_path).suffix}",
            lambda image: image.rotate(float(angle), expand=bool(expand), resample=Image.Resampling.BICUBIC))

    @core.module.tool
    async def flip(self, image_path: str, mode: str = "horizontal", output_path: str = ""):
        """
        Flips an image horizontally (mirror) or vertically.

        Args:
            image_path: Path to the image file.
            mode: "horizontal" (left-to-right mirror) or "vertical" (top-to-bottom flip).
            output_path: Optional destination path.
        """
        vertical = mode.lower().strip() == "vertical"
        mode = "vertical" if vertical else "horizontal"
        return await self._edit_image(
            image_path, output_path, "flip", f"flip {mode}", f"_flip_{mode}{Path(image_path).suffix}",
            ImageOps.flip if vertical else ImageOps.mirror)

    @core.module.tool
    async def apply_filter(self, image_path: str, filter_type: str = "grayscale", output_path: str = ""):
        """
        Applies a visual filter or enhancement to an image.

        Args:
            image_path: Path to the image file.
            filter_type: One of: "grayscale", "blur", "sharpen", "contour", "edge_enhance", "invert", "brightness_boost", "contrast_boost".
            output_path: Optional destination path.
        """
        name = filter_type.lower().strip()
        if name not in FILTERS:
            return self.result(f"Unsupported filter '{filter_type}'. Choose from: {', '.join(FILTERS)}.", success=False)
        return await self._edit_image(
            image_path, output_path, "filter", f"{name} filter", f"_{name}{Path(image_path).suffix}",
            lambda image: FILTERS[name](image if image.mode in ("RGB", "RGBA") else image.convert("RGB")))

    @core.module.tool
    async def convert_format(self, image_path: str, format: str = "png", output_path: str = ""):
        """
        Converts an image to another file format (PNG, JPEG, WEBP, BMP).

        Args:
            image_path: Path to the image file.
            format: Target format extension ("png", "jpeg", "webp", "bmp").
            output_path: Optional destination path.
        """
        extension = "." + format.lower().strip().lstrip(".")
        if extension not in self.media_types:
            return self.result(f"Unsupported format '{format}'.", success=False)
        if output_path:
            output_path = str(Path(output_path).with_suffix(extension))
        return await self._edit_image(
            image_path, output_path, "convert_format", f"convert to {extension[1:]}", "_converted" + extension, lambda image: image)

    @core.module.tool
    async def get_info(self, image_path: str):
        """
        Retrieves image metadata including dimensions, format, color mode, and filesize.

        Args:
            image_path: Path to the image file.
        """
        path = self._safe_image_path(image_path)
        if not os.path.isfile(path):
            return self.result(f"File not found: {image_path}", success=False)
        try:
            with Image.open(path) as image:
                return self.result({
                    "path": path,
                    "filename": os.path.basename(path),
                    "width": image.width,
                    "height": image.height,
                    "aspect_ratio": round(image.width / image.height, 2),
                    "format": image.format,
                    "mode": image.mode,
                    "size_kb": round(os.path.getsize(path) / 1024, 2)
                })
        except Exception as error:
            return self.result(f"Failed to read image info: {core.detail_error(error)}", success=False)

    @core.module.tool
    async def list_images(self, limit: int = 20):
        """
        Lists recently generated or edited images stored in the output directory.

        Args:
            limit: Maximum number of image records to return (default 20).
        """
        return self.result(self._recent_images((self._get_output_dir(), self.output_dir), limit))

    def _recent_images(self, folders, limit, exclude=()):
        files = []
        for folder in dict.fromkeys(os.path.realpath(path) for path in folders):
            if not os.path.isdir(folder):
                continue
            with os.scandir(folder) as entries:
                for entry in entries:
                    if (entry.name in exclude or not entry.is_file(follow_symlinks=False)
                        or os.path.splitext(entry.name)[1].lower() not in self.media_types):
                        continue
                    try:
                        stat = entry.stat(follow_symlinks=False)
                    except FileNotFoundError:
                        continue
                    if stat.st_size:
                        files.append((stat.st_mtime, entry.path, entry.name))

        files.sort(reverse=True)
        return [{
            "filename": name,
            "path": path,
            "modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(modified))
        } for modified, path, name in files[:max(1, min(int(limit), 100))]]

    def _edited_image(self, name: str) -> str:
        """Full path of a picture in the image output folder, or empty."""
        path = os.path.join(self._get_output_dir(), os.path.basename(name))
        is_picture = os.path.splitext(path)[1].lower() in self.media_types and os.path.isfile(path)
        return path if is_picture and not os.path.islink(path) else ""

    # =========================================================================
    # WebUI API Routes (/api/ext/stable_diffusion/...)
    # =========================================================================

    @webui.route("view")
    async def _route_view(self, body=None, query=None):
        """Streams image binary with correct Content-Type."""
        path = self._edited_image((query or {}).get("file", ""))
        if not path:
            raise fastapi.HTTPException(status_code=404, detail="Image not found")
        return fastapi.responses.FileResponse(
            path, media_type=self.media_types[os.path.splitext(path)[1].lower()], headers={"Cache-Control": "private, no-cache"})

    @webui.route("settings")
    async def _route_get_settings(self, body=None, query=None):
        """Returns image generation & editing settings and the providers to choose from."""
        providers = [{"id": provider["id"], "name": provider["name"], "enabled": provider["enabled"]}
                     for provider in self.manager.API.get_providers()]
        endpoint = self.config.get("endpoint") or "auto"
        provider = self._provider_for_endpoint(endpoint, providers)
        return {
            "enabled": self.config.get("enabled") is not False,
            "selected_provider": self.config.get("backend") == "selected_provider",
            "ask_before_generate": bool(self.config.get("ask_before_generate")),
            "endpoint": provider["id"] if provider else endpoint,
            "quality": self.config.get("quality") or "high",
            "providers": providers
        }

    @webui.route("settings", method="POST", admin_only=True)
    async def _route_save_settings(self, body=None, query=None):
        """Saves image generation settings."""
        body = body or {}
        enabled_changed = "enabled" in body and body["enabled"] != self.config.get("enabled")
        for key in ("enabled", "ask_before_generate", "endpoint", "quality"):
            if key in body:
                self.config.set(key, body[key])
        core.config.config.save()
        if enabled_changed:
            await self.manager.reload_module(self.name)
        return self.result({"saved": True})

    # =========================================================================
    # User Command (/images)
    # =========================================================================

    @core.module.command("images", help={
        "list": "Lists recent generated/edited images",
        "dir": "Shows generated and edited image folders"
    })
    async def images_command(self, args: list):
        """View recent images directly in chat."""
        sub = args[0] if args else "list"
        if sub == "dir":
            return f"Generated images: `{self.output_dir}`\nEdited images: `{self._get_output_dir()}`"

        res = await self.list_images(limit=10)
        if not res["content"]:
            return "No images found in output folder."
        return "\n".join(["**Recent Images**:", *(f"- `{image['filename']}` ({image['modified']})" for image in res["content"])])
