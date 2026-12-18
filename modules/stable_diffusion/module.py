# Stable diffusion module: sdcpp, a1111, openai, thenoise.

import core
import channels.webui.api as webui
import aiohttp
import base64
import json
import os
import re
import time
import random
import asyncio
import hashlib
import io
import zipfile
from fastapi import Response
from .image_tools import ImageTools

def _swallow_task_result(task):
    # consume a detached task's outcome so asyncio never logs it as
    # never-retrieved (the cancellation path has already answered the UI)
    if not task.cancelled():
        task.exception()

class StableDiffusion(ImageTools, core.module.Module):
    """Lets you or your AI generate images using Stable Diffusion. supports a variety of backends"""
    category = 'media'
    dependencies = ['pillow']

    # -- AI GENERATED CODE (GPT-6.2-Sol) :: 2026-11-22 harness:Codex
    # The tool registry discovers methods declared on the concrete module.
    add_text = ImageTools.add_text
    resize = ImageTools.resize
    crop = ImageTools.crop
    rotate = ImageTools.rotate
    flip = ImageTools.flip
    apply_filter = ImageTools.apply_filter
    convert_format = ImageTools.convert_format
    get_info = ImageTools.get_info
    list_images = ImageTools.list_images
    set_image_model = ImageTools.set_image_model

    settings = {
        "enabled": {
            "type": "boolean",
            "default": True,
            "description": "Enable or disable AI image generation and editing."
        },
        "generation": {
            "type": "select",
            "default": "auto",
            "description": "Choose whether the AI can generate images. Editing stays available.",
            "options": {
                "auto": "Generation and editing",
                "disabled": "Editing only"
            }
        },
        "ask_before_generate": {
            "type": "boolean",
            "default": False,
            "description": "Ask for confirmation before AI image generation or editing."
        },
        "approval_timeout": {
            "type": "number",
            "default": 60,
            "description": "Seconds to wait for an approval answer before cancelling the action. Capped by core.tool_timeout minus 2 seconds."
        },
        "endpoint": {
            "type": "string",
            "default": "auto",
            "description": "Configured provider endpoint for image generation (or 'auto')."
        },
        "quality": {
            "type": "select",
            "default": "high",
            "options": {
                "high": "High (best quality)",
                "standard": "Standard",
                "hd": "HD (Ultra)"
            },
            "description": "Generation quality level (applies to DALL-E 3; mapped to standard/hd)."
        },
        "openai_api_key": {
            "type": "string",
            "default": "",
            "description": "API key for the fallback image endpoint.",
            "depends": {"backend": "selected_provider"}
        },
        "openai_api_url": {
            "type": "string",
            "default": "https://api.openai.com/v1",
            "description": "Base URL for OpenAI-compatible image generations.",
            "depends": {"backend": "selected_provider"}
        },
        "openai_model": {
            "type": "string",
            "default": "dall-e-3",
            "description": "Model identifier for OpenAI image generation (e.g. dall-e-3, dall-e-2).",
            "depends": {"backend": "selected_provider"}
        },
        "output_directory": {
            "type": "string",
            "default": "data/images",
            "description": "Folder for edited images and images from the former Image Tools module."
        },

        'backend': {
            'description': "Image generation backend",
            'default': 'sdcpp',
            "type": "select",
            "options": {
                "sdcpp": "stable-diffusion.cpp server or a compatible server such as koboldcpp's image server",
                "openai": "OpenAI API-compatible endpoint, such as lemonade",
                "selected_provider": "Use selected image provider",
                "mock": "Offline placeholder",
                "a1111": "Automatic1111",
                "thenoise": "TheNoise - an image generation server specifically for AMD hardware"
            }
        },
        'URL': {
            'description': 'The address of the engine server',
            'default': '127.0.0.1:8080'
        },
        'model': {
            'description': "Model name (only used by the 'openai' backend; empty = server default)",
            'default': '',
            "depends": {"backend": "openai"}
        },
        'resolution': {
            'description': "The resolution to use for your generated images",
            'default': 'HD',
            'type': 'select',
            'options': {
                'LOW': 'LOW (x0.5) - portrait 256×384, landscape 384×256',
                'SD': 'SD (x1) - portrait 512×768, landscape 768×512',
                'HD': 'HD (x2) - portrait 1024×1536, landscape 1536×1024',
                'QHD': 'QHD (x3) - portrait 1536×2304, landscape 2304×1536',
                '3K': '3K (x4) - portrait 2048×3072, landscape 3072×2048',
                '4K': '4K UHD (x5) - portrait 2560×3840, landscape 3840×2560 (needs a model that handles large resolutions)',
            }
        },
        "cfg_scale": {
            "description": "CFG scale to use for the image generation model. This determines how closely the model should follow the prompt - the lower the cfg, the more creative it will be. Some models (such as z-image turbo) need a very low cfg (like below 2) for them to work properly.",
            "default": 6
        },
        "steps": {
            "description": "Amount of generation steps that should be used",
            "default": 20
        },
        "sampler": {
            "description": "Name of the sampler to use. Leave blank to default to the server's setting",
            "default": ""
        },
        "extra_instructions": {
            "type": "long_text",
            "description": "Extra instructions for the AI to follow when making a call to generate an image. For example 'for every part that features text, fully write out the text that should be depicted'",
            "default": ""
        },
        "global_prompt": {
            "type": "long_text",
            "description": "Modifies every stable diffusion prompt so you can prepend or append things you want. For example: score_9, score_8, masterpiece.. and so on. Use `{prompt}` to specify where the original prompt should be. Without `{prompt}`, it defaults to prepending your global prompt to the original prompt",
            "default": ""
        },
        "global_negative_prompt": {
            "type": "long_text",
            "description": "Like the global prompt, but for the negative prompt",
            "default": ""
        },
        "insert_categories_into_system_prompt": {
            "description": "Whether to add the list of available stable diffusion categories to the system prompt. Makes the AI aware of which categories are available to categorize your images into.",
            "default": True
        },
        'output_folder': {
            'description': 'Folder where generated images are saved and served from',
            'default': '~/gen_images'
        },
        'push_image': {
            'description': 'Also push each generated image straight into the chat as a separate message. When off (default), the tool only returns an {{sd|token}} tag the AI inserts wherever it wants the picture to appear.',
            'default': False,
            'type': 'boolean'
        },
        'enable_gallery': {
            'description': 'Show the gallery sidebar tab',
            'default': True,
            "depends": "enable_webui_extension"
        },
    }

    # an image's unique id: 7 lowercase alnum chars, encoded as the last
    # dot-part of the filename (<slug>.<token>.png and its
    # <slug>.<token>.json sidecar, or a bare <token>.png for nameless and
    # pre-name files), so the token -> file mapping survives even if every
    # metadata file is ever lost
    TOKEN_RE = re.compile('^[a-z0-9]{7}$')

    # the named resolution tiers, in cycle order for the gallery's
    # quick-setting button (must mirror the 'resolution' select options)
    RESOLUTION_TIERS = ('LOW', 'SD', 'HD', 'QHD', '3K', '4K')

    # -- AI GENERATED CODE (GPT-6.2-Sol) :: 2026-11-24 08:11 +08:00 harness:Codex
    MODEL_CATALOG_PATHS = {
        'sdcpp': '/sdcpp/v1/recipes',
        'a1111': '/sdapi/v1/sd-models',
        'sdnext': '/sdapi/v1/sd-models',
        'openai': '/v1/models',
    }

    # Holds the cancel flag and engine job info for a manual gallery generation.
    _manual_gen = None

    @property
    def asset_mounts(self):
        # expose the image folder and cached thumbnails to the webui
        folder = self.config.get('output_folder')
        if folder:
            folder = os.path.expanduser(folder)
            return {'gen': folder, 'thumbs': os.path.join(folder, '.thumbs')}
        return {}

    # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-16 15:42 +08:00 harness:Antigravity
    def _thumbs_dir(self) -> str:
        thumbs = os.path.join(self.output_dir, '.thumbs')
        os.makedirs(thumbs, exist_ok=True)
        return thumbs

    def _ensure_thumbnail_sync(self, source_path: str, thumb_key: str) -> str | None:
        if not source_path or not os.path.isfile(source_path):
            return None
        try:
            thumbs = self._thumbs_dir()
            dest = os.path.join(thumbs, f"{thumb_key}.webp")
            if os.path.isfile(dest) and os.path.getmtime(dest) >= os.path.getmtime(source_path):
                return f"/ext-assets/stable_diffusion/thumbs/{thumb_key}.webp"
            from PIL import Image
            with Image.open(source_path) as img:
                if img.mode not in ("RGB", "RGBA"):
                    img = img.convert("RGB")
                img.thumbnail((480, 480), Image.Resampling.LANCZOS)
                tmp = dest + ".tmp"
                img.save(tmp, format="WEBP", quality=80, method=4)
                os.replace(tmp, dest)
            return f"/ext-assets/stable_diffusion/thumbs/{thumb_key}.webp"
        except Exception:
            return None

    def _remove_thumbnail_quiet(self, thumb_key: str):
        if not thumb_key:
            return
        try:
            os.remove(os.path.join(self.output_dir, '.thumbs', f"{thumb_key}.webp"))
        except OSError:
            pass

    async def on_ready(self):
        self._prepare_image_tools()
        starting = not hasattr(self, "output_dir")
        self.output_dir = self.asset_mounts.get('gen') or os.path.join(
            os.path.dirname(os.path.abspath(__file__)), 'webui', 'assets')
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir, exist_ok=True)
        # sweep files left by generations killed mid-flight: an empty
        # <token>.png never becomes a real image, and a <token>.json whose
        # picture is gone (or still an empty placeholder) is dead weight
        try:
            for fname in os.listdir(self.output_dir) if starting else ():
                if fname.endswith('.png') and self._stem_token(fname[:-4]):
                    stale = os.path.join(self.output_dir, fname)
                    if os.path.getsize(stale) == 0:
                        os.remove(stale)
                elif fname.endswith('.json') and self._stem_token(fname[:-5]):
                    img = os.path.join(self.output_dir, fname[:-5] + '.png')
                    if not (os.path.exists(img) and os.path.getsize(img) > 0):
                        os.remove(os.path.join(self.output_dir, fname))
        except Exception:
            pass
        # gallery category registry: everything the sidecars know, ready
        # for the system prompt and the dropdowns (it grows live as new
        # categories are recorded)
        self._categories = set()
        self._load_categories()
        self.channel.log(self.name, 'Stable Diffusion Module ready. Backend: {} @ {} | images: {}'.format(
            self.config.get('backend'), self.config.get('URL'), self.output_dir))

    # ---- legacy token manifest (sd_manifest.json) -------------------------
    # metadata now lives in per-image sidecars (<token>.json). the old single
    # manifest is still READ as a fallback so pre-sidecar images keep their
    # captions, but nothing is written to it anymore.

    def _manifest_path(self):
        return os.path.join(self.output_dir, 'sd_manifest.json')

    def _load_manifest(self):
        try:
            with open(self._manifest_path()) as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _new_token(self):
        alphabet = 'abcdefghijklmnopqrstuvwxyz0123456789'
        while True:
            token = ''.join(random.choice(alphabet) for _ in range(7))
            # claim it right away with an empty placeholder file, so two
            # concurrent generations can never pick the same token (the
            # actual bytes are written over it when generation finishes;
            # the route hides the empty placeholder until then)
            try:
                with open(os.path.join(self.output_dir, token + '.png'), 'xb') as f:
                    f.close()
                return token
            except FileExistsError:
                continue

    def _record_image(self, base, meta):
        # the image's metadata sidecar: <base>.json sits next to
        # <base>.png (the base being <slug>.<token>, or a bare <token>)
        # and is the single self-contained home for everything
        # this picture was made with (prompt, negative prompt, resolution,
        # cfg, steps, sampler, seed, backend, date...). atomic write:
        # never leave a half-written sidecar behind
        path = os.path.join(self.output_dir, base + '.json')
        tmp = path + '.tmp'
        with open(tmp, 'w') as f:
            json.dump(meta, f, indent=2)
        os.replace(tmp, path)
        self._categories.add(meta.get('category') or 'general')
        return meta

    def _load_categories(self):
        # rebuild the category registry from the sidecars on disk
        try:
            names = os.listdir(self.output_dir)
        except Exception:
            return
        for fname in names:
            if not fname.endswith('.json') or not self._stem_token(fname[:-5]):
                continue
            try:
                with open(os.path.join(self.output_dir, fname)) as f:
                    data = json.load(f)
            except Exception:
                continue
            if isinstance(data, dict) and data.get('category'):
                self._categories.add(str(data['category']))

    def _image_categories(self):
        # 'general' anchors the list like the chat categories do
        cats = set(self._categories)
        cats.add('general')
        return sorted(cats)

    @staticmethod
    def _clean_category(value):
        # one canonical spelling per category: trimmed, lowercased, inner
        # whitespace collapsed; empty means the catch-all
        cat = ' '.join(str(value or '').split()).lower()
        return cat or 'general'

    def _display_name(self, value):
        return str(value or '').replace('_', ' ')

    @staticmethod
    def _slugify(value):
        # a filesystem-safe echo of an image's name: lowercase words joined
        # by single dashes, everything else falling by the wayside, capped
        # so filenames stay readable; '' (no usable name at all) means the
        # picture lives under a plain <token> filename
        slug = re.sub('[^a-z0-9]+', '-', str(value or '').lower()).strip('-')
        return slug[:40]

    def _stem_token(self, stem):
        # the token hiding in a file stem: the last dot-part of
        # '<slug>.<token>', or the bare '<token>' of nameless and pre-name
        # files; '' for anything that is not one of ours
        part = stem.rsplit('.', 1)[-1]
        return part if self.TOKEN_RE.match(part) else ''

    def _base_for_token(self, token):
        # the stem of a stored picture on disk: <slug>.<token> when its
        # file carries the name, plain <token> when it does not; None when
        # no png answers to the token at all
        try:
            for fname in os.listdir(self.output_dir):
                if not fname.endswith('.png'):
                    continue
                stem = fname[:-4]
                if stem == token or stem.endswith('.' + token):
                    return stem
        except Exception:
            pass
        return None

    async def on_system_prompt(self):
        output = []

        sysprompt = self.config.get("extra_instructions")
        if sysprompt:
            output.append(f"When generating images using stable diffusion, follow these instructions exactly: {sysprompt}")

        if self.config.get("insert_categories_into_system_prompt"):
            cats = self._image_categories()
            if len(cats) > 1:
                output.append("Available categories to categorise generated images into: {}".format(
                    ", ".join(cats)))

        if not output:
            return None

        return "\n".join(output)

    async def _current_chat_id(self):
        # the chat in focus when the picture was made: the gallery links
        # the image back to the conversation that spawned it
        try:
            chat = await self.channel.chats.get_focused()
            if not chat:
                return ''
            return chat.get("id")
        except Exception:
            return ''  # a channel without chat context has none

    def _meta_for(self, name, prompt, negative_prompt, seed, width, height,
                  orientation, aspect_ratio, cfg_scale, steps, sampler, backend,
                  chat_id, category):
        # the full recipe of one image, persisted as its sidecar
        return {
            'name': name,
            'chat_id': chat_id,
            'category': category,
            'prompt': prompt,
            'negative_prompt': negative_prompt,
            'seed': seed,
            # the real pixel size: the frontend stamps it on the <img> so
            # lazy loads reserve their box instead of reflowing the page
            'width': width,
            'height': height,
            'orientation': orientation,
            'aspect_ratio': str(aspect_ratio or '').strip(),
            'cfg_scale': cfg_scale,
            'steps': steps,
            # an empty sampler means the server's own default was used;
            # the field is kept either way, the gallery spells it out
            'sampler': sampler,
            'backend': backend,
            'date': time.strftime('%Y-%m-%d %H:%M:%S'),
        }

    async def _finalize_image(self, token, slug, image_bytes, meta):
        # persist + announce: the gallery wall grows the moment the
        # bytes land. the broadcast failing (non-webui channel) must
        # never lose the image itself. the bytes land on the claimed
        # <token>.png placeholder first (that claim is what guarantees
        # token uniqueness), then slide into their named home:
        # <slug>.<token>.png when the picture has a name worth carrying.
        png = os.path.join(self.output_dir, token + '.png')
        with open(png, 'wb') as f:
            f.write(image_bytes)
        base = slug + '.' + token if slug else token
        final = os.path.join(self.output_dir, base + '.png')
        if final != png:
            try:
                os.replace(png, final)
            except OSError:
                base = token  # the name was refused: plain token.png will do
        entry = self._record_image(base, meta)
        entry['url'] = '/ext-assets/stable_diffusion/gen/{}.png'.format(base)
        thumb_url = await asyncio.to_thread(
            self._ensure_thumbnail_sync, os.path.join(self.output_dir, base + '.png'), base
        )
        if thumb_url:
            entry['thumb_url'] = thumb_url
        entry['name'] = self._display_name(entry.get('name'))
        try:
            await self.channel.websocket_manager.broadcast({
                'type': 'sd_new_image', 'token': token, 'meta': entry})
        except Exception:
            pass  # the frontend map refresh picks it up
        return entry

    def _base_url(self):
        api_url = self.config.get('URL')
        if not api_url.startswith('http'):
            api_url = 'http://' + api_url
        return api_url.rstrip('/')

    def _resolution_for(self, orientation, aspect_ratio='', model=''):
        # (w, h) from the configured tier, the requested orientation and an
        # optional 'W:H' aspect ratio. Base aspect: portrait 512x768,
        # landscape 768x512; a given ratio reshapes the frame while keeping
        # the tier's pixel budget, rounded to SD-friendly multiples of 8.
        # Returns (w, h) or None.
        tiers = {'LOW': 0.5, 'SD': 1, 'HD': 2, 'QHD': 3, '3K': 4, '4K': 5}
        raw = str(self.config.get('resolution') or 'SD').upper().strip()
        multiplier = tiers.get(raw)
        if multiplier is None:
            # legacy numeric setting values ('1'-'5', optionally 'x'-prefixed)
            try:
                multiplier = float(raw.lstrip('X'))
            except ValueError:
                return None
        if multiplier < 0.5:
            return None
        orient = (orientation or 'portrait').lower().strip()
        if orient not in ('portrait', 'landscape'):
            return None
        w, h = int(512 * multiplier), int(768 * multiplier)
        ratio = str(aspect_ratio or '').strip().lower().replace('\u00d7', 'x').replace(':', 'x')
        if ratio:
            parts = ratio.split('x')
            if len(parts) != 2:
                return None
            try:
                rw, rh = float(parts[0]), float(parts[1])
            except ValueError:
                return None
            if rw <= 0 or rh <= 0 or rw / rh < 0.2 or rw / rh > 5:
                return None
            area = (512 * multiplier) * (768 * multiplier)
            w = (area * (rw / rh)) ** 0.5
            h = area / w
            w = max(8, int(round(w / 8)) * 8)
            h = max(8, int(round(h / 8)) * 8)
        # orientation has the final say on tall vs wide, so a ratio that
        # fights it (a wide one asked in portrait) is simply flipped
        if orient == 'portrait' and w > h:
            w, h = h, w
        if orient == 'landscape' and h > w:
            w, h = h, w
        # -- AI GENERATED CODE (GPT-6.2-Sol) :: 2026-11-23 21:06 +08:00 harness:Codex
        if self.config.get("backend") == "selected_provider":
            return self._selected_provider_resolution(w, h, model)
        return w, h

    # -- AI GENERATED CODE (GPT-6.2-Sol) :: 2026-11-24 08:07 +08:00 harness:Codex
    async def _backend_image_models(self, session, base, backend):
        path = self.MODEL_CATALOG_PATHS[backend]
        async with session.get(base + path, timeout=aiohttp.ClientTimeout(total=8)) as response:
            if response.status in (404, 405, 501):
                return {}
            response.raise_for_status()
            catalog = await response.json(content_type=None)

        if backend == 'sdcpp':
            recipes = {}
            for recipe in catalog.get('recipes', []):
                components = recipe.get('models') or {}
                if not components or (recipe.get('defaults') or {}).get('video_frames'):
                    continue
                if any(not components.get(slot['id']) for slot in recipe['slots'] if slot['required']):
                    continue
                if any(not any(components.get(slot) for slot in group) for group in recipe.get('required_any', [])):
                    continue
                recipes[recipe['id']] = recipe['name']
            return recipes

        if backend != 'openai':
            return {item['title']: item['title'] for item in catalog if item.get('title')}

        registered = {
            model['id']: model
            for provider in self.manager.API.get_providers()
            if provider['enabled'] and (provider.get('url') or '').rstrip('/') == base + '/v1'
            for model in provider['models']
        }
        models = {}
        for item in catalog.get('data', []):
            name = item.get('id')
            model = registered.get(name, {})
            if name and model.get('enabled', True) and (model.get('is_image') or 'image' in (item.get('labels') or [])):
                models[name] = name
        return models

    # ---- per-backend generators: each returns raw image bytes ----

    async def _gen_sdcpp(self, session, base, prompt, negative, steps, width, height, cfg, sampler, seed, note=None, model=''):
        payload = {
            'prompt': prompt,
            'negative_prompt': negative,
            'width': width,
            'height': height,
            'steps': steps,
            'cfg_scale': cfg,
            'seed': seed,
        }
        if sampler:
            payload['sampling_method'] = sampler
        if model:
            payload['model'] = {'recipe': model}
        async with session.post(base + '/sdcpp/v1/img_gen', json=payload) as resp:
            resp.raise_for_status()
            job = await resp.json()
        job_id = job.get('id')
        if not job_id:
            raise RuntimeError('sdcpp did not return a job id')
        if note is not None:
            # hand the job id to the caller (a cancelled manual generation
            # uses it to ask the server to drop the job)
            note['job_id'] = job_id
        deadline = time.time() + 300
        while time.time() < deadline:
            await asyncio.sleep(1)
            async with session.get('{}/sdcpp/v1/jobs/{}'.format(base, job_id),
                                   headers={'Cache-Control': 'no-store'}) as resp:
                resp.raise_for_status()
                job = await resp.json()
            status = job.get('status')
            if status in ('completed', 'succeeded'):
                images = (job.get('result') or {}).get('images') or []
                if not images:
                    raise RuntimeError('sdcpp job finished with no images')
                return base64.b64decode(images[0].get('b64_json', ''))
            if status in ('failed', 'cancelled', 'error'):
                raise RuntimeError('sdcpp job failed: {}'.format(
                    (job.get('error') or {}).get('message', status)))
        raise RuntimeError('sdcpp job timed out')

    # 'note' carries the sdcpp job id back to the caller; other engines ignore it.
    async def _gen_a1111(self, session, base, prompt, negative, steps, width, height, cfg, sampler, seed, note=None, model=''):
        payload = {
            'prompt': prompt,
            'negative_prompt': negative,
            'steps': steps,
            'width': width,
            'height': height,
            'cfg_scale': cfg,
            'seed': seed,
        }
        if sampler:
            payload['sampler_name'] = sampler
        if model:
            payload['override_settings'] = {'sd_model_checkpoint': model}
            payload['override_settings_restore_afterwards'] = True
        async with session.post(base + '/sdapi/v1/txt2img', json=payload) as resp:
            resp.raise_for_status()
            data = await resp.json()
        images = data.get('images', [])
        if not images:
            raise RuntimeError('No images returned by the A1111 API.')
        return base64.b64decode(images[0])

    async def _gen_openai(self, session, base, prompt, negative, steps, width, height, cfg, sampler, seed, note=None, model=''):
        payload = {
            'prompt': prompt,
            'n': 1,
            'size': '{}x{}'.format(width, height),
            'response_format': 'b64_json',
        }
        model = model or self.config.get('model')
        if model:
            payload['model'] = model
        # non-standard extras; servers that know them use them, others ignore
        for key, val in (('negative_prompt', negative), ('steps', steps),
                         ('cfg_scale', cfg), ('seed', seed)):
            if val not in ('', -1, None):
                payload[key] = val
        async with session.post(base + '/v1/images/generations', json=payload) as resp:
            resp.raise_for_status()
            data = await resp.json()
        items = data.get('data', [])
        if not items or not items[0].get('b64_json'):
            raise RuntimeError('OpenAI image API returned no image data.')
        return base64.b64decode(items[0]['b64_json'])

    async def _gen_thenoise(self, session, base, prompt, negative, steps, width, height, cfg, sampler, seed, note=None):
        payload = {
            'prompt': prompt,
            'negative_prompt': negative,
            'steps': steps,
            'width': width,
            'height': height,
            'guidance_scale': cfg,
            'seed': seed,
        }
        s = (sampler or '').lower().replace(' ', '_')
        if s in ('euler', 'er_sde'):
            payload['sampler'] = s
        async with session.post(base + '/text2image', json=payload) as resp:
            resp.raise_for_status()
            return await resp.read()  # raw PNG

    def _apply_global_prompts(self, prompt: str, negative_prompt: str):
        # use global prompts
        global_prompt = self.config.get("global_prompt")
        if global_prompt:
            if "{prompt}" in global_prompt.lower():
                # replace {prompt} with the original prompt
                prompt = str(global_prompt).replace("{prompt}", prompt)
            else:
                # prepend it
                prompt = str(", ".join((global_prompt, prompt)))

        global_negative_prompt = self.config.get("global_negative_prompt")
        if global_negative_prompt:
            if "{prompt}" in global_negative_prompt.lower():
                # replace {prompt} with the original negative prompt
                negative_prompt = str(global_negative_prompt).replace("{prompt}", negative_prompt)
            else:
                # prepend it
                negative_prompt = str(", ".join((global_negative_prompt, negative_prompt)))

        return prompt, negative_prompt

    async def _generate_image_internal(self, prompt, negative_prompt='', steps=8, width=1024,
                                       height=1024, cfg_scale=1.0, sampler_name='', seed=-1,
                                       note=None, model='', provider=None):
        backend = (self.config.get('backend') or 'sdcpp').lower()
        if model and backend != 'selected_provider' and backend not in self.MODEL_CATALOG_PATHS:
            return None, "This backend uses its configured image model."
        if backend in ('selected_provider', 'mock'):
            try:
                if backend == 'mock':
                    return await asyncio.to_thread(self._generate_mock, prompt, (width, height)), None
                return await self._generate_selected_provider(prompt, f'{width}x{height}', model, provider), None
            except TimeoutError:
                return None, "Image generation timed out."
            except Exception as error:
                return None, str(error) or type(error).__name__
        base = self._base_url()
        gen = {
            'sdcpp': self._gen_sdcpp,
            'a1111': self._gen_a1111,
            'sdnext': self._gen_a1111,   # SD.Next speaks A1111
            'openai': self._gen_openai,
            'thenoise': self._gen_thenoise,
        }.get(backend)

        if gen is None:
            return None, "Unknown backend '{}'. Use sdcpp, a1111, openai, or thenoise.".format(backend)

        timeout = aiohttp.ClientTimeout(total=300)
        try:
            async with aiohttp.ClientSession(timeout=timeout) as session:
                model_override = {}
                if model:
                    if model not in await self._backend_image_models(session, base, backend):
                        return None, "Image model is unavailable. Reload the gallery to see available models."
                    model_override['model'] = model
                if note is not None:
                    if note['cancel'].is_set():
                        return None, None
                    note['engine'] = (backend, base)
                image_bytes = await gen(session, base, prompt, negative_prompt, steps,
                                        width, height, cfg_scale, sampler_name, seed,
                                        note=note, **model_override)
            return image_bytes, None
        except TimeoutError:
            return None, "Image generation timed out."
        except Exception as e:
            return None, str(e) or type(e).__name__

    @core.module.tool
    async def generate_image(self, prompt, name='', negative_prompt='', category='', seed=-1, orientation='portrait', aspect_ratio=''):
        """Generate an image and get an inline tag to place it in your messages.
        The orientation argument must be either 'portrait' (tall) or 'landscape' (wide); pick whichever suits the subject. You can supply an aspect ratio, e.g. '3:2' or '16:9'
        The seed used is returned: pass it back with an adjusted prompt to refine this same image. Omit seed (or pass -1) for a brand new image."""
        seed = int(seed)
        if seed < 0:
            seed = random.randint(0, 2**32 - 1)
        orientation = (orientation or 'portrait').lower().strip()
        category = self._clean_category(category)
        parsed = self._resolution_for(orientation, aspect_ratio)

        if parsed is None:
            if orientation not in ('portrait', 'landscape'):
                return self.result("Invalid orientation '{}'. Use 'portrait' or 'landscape'.".format(
                    orientation), success=False)
            if str(aspect_ratio or '').strip():
                return self.result("Invalid aspect ratio '{}'. Use the format 'W:H', e.g. '1:1', '4:3' or '16:9'.".format(
                    aspect_ratio), success=False)
            return self.result("Invalid resolution setting '{}'. Use LOW, SD, HD, QHD, 3K or 4K.".format(
                self.config.get("resolution")), success=False)

        width, height = parsed
        # -- AI GENERATED CODE (GPT-6) :: 2026-11-21 18:19:00 +08:00 harness:Codex
        if self._generation_disabled():
            return self.result("AI image generation is disabled in settings.", success=False)
        refusal = await self.authorize_image_action("Generate image?", prompt)
        if refusal:
            return self.result(refusal, success=False)
        steps = self.config.get("steps")
        cfg_scale = self.config.get("cfg_scale")
        sampler = self.config.get("sampler")
        backend = (self.config.get("backend") or "sdcpp").lower()
        token = self._new_token()
        prompt, negative_prompt = self._apply_global_prompts(prompt, negative_prompt)

        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-13 18:59 +08:00 harness:Antigravity
        try:
            image_bytes, err = await self._generate_image_internal(
                prompt, negative_prompt,
                steps=steps,
                width=width, height=height,
                cfg_scale=cfg_scale,
                sampler_name=sampler,
                seed=seed
            )
        except asyncio.CancelledError:
            try:
                os.remove(os.path.join(self.output_dir, token + '.png'))
            except Exception:
                pass
            raise

        if err or not image_bytes:
            # release the claimed token slot
            try:
                os.remove(os.path.join(self.output_dir, token + '.png'))
            except Exception:
                pass
            return self.result(err or "Image generation returned no image data.", success=False)

        slug = self._slugify(name)
        entry = await self._finalize_image(token, slug, image_bytes, self._meta_for(
            name, prompt, negative_prompt, seed, width, height,
            orientation, aspect_ratio, cfg_scale, steps, sampler, backend,
            await self._current_chat_id(), category))

        tag = '{{sd|' + token + '}}'
        url = entry['url']
        image_path = os.path.abspath(os.path.join(self.output_dir, url.rsplit('/', 1)[-1]))
        tag_left = '{{sd|' + token + '|left}}'
        tag_right = '{{sd|' + token + '|right}}'
        pushed = False
        if self.config.get('push_image'):
            html = '<img src="{}" alt="{}" style="max-width: 100%; height: auto; border-radius: 8px; margin-top: 10px;">'.format(url, name or token)
            await self.channel.push({'role': 'assistant', 'content': html})
            pushed = True

        return ('Image generated. To show it, insert this tag verbatim anywhere in your reply: {} '
                '(placement tails also work: {} or {}). The tag keeps working in any later message. '
                'Seed used: {} - pass seed={} with an adjusted prompt to refine this same image; '
                'omit seed for a brand new one.{} Saved image: {}').format(
            tag, tag_left, tag_right,
            seed, seed, ' Image was also pushed to the chat.' if pushed else '', image_path)

    # ---- manual generation: the gallery sidebar's own generate form ------

    @webui.route('generation_models')
    async def _route_generation_models(self, body=None, query=None):
        backend = (self.config.get('backend') or 'sdcpp').lower()
        if backend == 'selected_provider':
            api = self.manager.API
            providers = api.get_providers()
            fixed = self._configured_image_provider(providers)
            default_model = self._get_image_model()
            default_provider_id = fixed['id'] if fixed else api.selected_provider_id(image=True)
            options = {}
            for provider in ([fixed] if fixed else providers):
                if not provider['enabled']:
                    continue
                provider_id = provider['id']
                for model in provider['models']:
                    name = model['id']
                    if not model['enabled'] or not model.get('is_image') or api.is_selected_model(name, provider_id):
                        continue
                    if (provider_id, name) == (default_provider_id, default_model):
                        continue
                    label = f"{name} ({provider.get('name') or provider_id})"
                    options[(provider_id, name)] = {'name': name, 'provider_id': provider_id, 'label': label}
            return {'models': list(options.values()), 'default_model': default_model}

        if backend not in self.MODEL_CATALOG_PATHS:
            return {'models': [], 'default_model': ''}
        async with aiohttp.ClientSession() as session:
            models = await self._backend_image_models(session, self._base_url(), backend)
        default_model = self.config.get('model') if backend == 'openai' else ''
        models.pop(default_model, None)
        return {
            'models': [{'name': name, 'label': label} for name, label in models.items()],
            'default_model': default_model,
        }

    async def _generate_for_gallery(self, prompt, negative_prompt, state, category,
                                    orientation='portrait', model='', provider_id=''):
        # one manual generation with config-driven defaults (orientation,
        # resolution tier, cfg, steps, sampler). when the cancel flag is
        # raised while the engine works, the finished picture is reaped
        # without ever being saved or announced.
        if state['cancel'].is_set():
            return {'cancelled': True}
        backend = (self.config.get('backend') or 'sdcpp').lower()
        provider = None
        if model and backend == 'selected_provider':
            fixed = self._configured_image_provider()
            if not provider_id or (fixed and fixed['id'] != provider_id):
                return self.result("Choose an image model from the configured provider.", success=False)
            # -- AI GENERATED CODE (GPT-6.2-Sol) :: 2026-11-24 08:26 +08:00 harness:Codex
            api = self.manager.API
            provider, image_model = api.find_provider_for_model(model, provider_id)
            if not image_model or not image_model.get('is_image') or api.is_selected_model(image_model['id'], provider_id):
                return self.result("Image model is unavailable. Reload the gallery to see available models.", success=False)
            model = image_model['id']
        elif provider_id:
            return self.result("The image backend has changed. Reload the gallery to see available models.", success=False)

        parsed = self._resolution_for(orientation, model=model)
        if parsed is None:
            return self.result("Invalid resolution setting '{}'. Use LOW, SD, HD, QHD, 3K or 4K.".format(
                self.config.get('resolution')), success=False)
        width, height = parsed
        steps = self.config.get('steps')
        cfg_scale = self.config.get('cfg_scale')
        sampler = self.config.get('sampler')
        seed = random.randint(0, 2**32 - 1)
        token = self._new_token()
        prompt, negative_prompt = self._apply_global_prompts(prompt, negative_prompt)
        image_bytes, err = await self._generate_image_internal(
            prompt, negative_prompt,
            steps=steps, width=width, height=height,
            cfg_scale=cfg_scale, sampler_name=sampler,
            seed=seed, note=state, model=model, provider=provider
        )
        png = os.path.join(self.output_dir, token + '.png')
        if err or state['cancel'].is_set() or not image_bytes:
            # failed, or cancelled while the engine was still working:
            # release the token slot and drop whatever came back
            try:
                os.remove(png)
            except Exception:
                pass
            if err or not state['cancel'].is_set():
                return self.result(err or "Image generation returned no image data.", success=False)
            return {'cancelled': True}
        await self._finalize_image(token, '', image_bytes, self._meta_for(
            '', prompt, negative_prompt, seed, width, height,
            orientation, '', cfg_scale, steps, sampler, backend,
            await self._current_chat_id(), category))
        return {'cancelled': False, 'token': token, 'seed': seed}

    async def _interrupt_backend(self, state):
        # best-effort engine-side stop: our wait is already gone, this just
        # keeps the engine from finishing work nobody wants. servers without
        # such an endpoint keep rendering into the void - the result gets
        # discarded either way, so every failure here is silent on purpose.
        backend, base = state['engine']
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
                if backend in ('a1111', 'sdnext'):
                    await session.post(base + '/sdapi/v1/interrupt')
                elif backend == 'sdcpp' and state.get('job_id'):
                    await session.request('DELETE', '{}/sdcpp/v1/jobs/{}'.format(
                        base, state['job_id']))
        except Exception:
            pass

    @webui.route('generate', method='POST')
    async def _route_generate(self, body=None, query=None):
        """One manual gallery generation: {prompt, negative_prompt?, category?,
        orientation?, model?, provider_id?}. Discard images finished after cancellation."""
        if self._manual_gen is not None:
            return self.result("A manual generation is already running.", success=False)
        body = body or {}
        if not isinstance(body, dict):
            return self.result("Expected an image generation request object.", success=False)
        prompt = str(body.get('prompt') or '').strip()
        if not prompt:
            return self.result("A prompt is required.", success=False)
        negative = str(body.get('negative_prompt') or '')
        category = self._clean_category(body.get('category'))
        orientation = ('landscape'
                       if str(body.get('orientation') or '').lower() == 'landscape'
                       else 'portrait')
        model, provider_id = body.get('model', ''), body.get('provider_id', '')
        if not isinstance(model, str) or not isinstance(provider_id, str):
            return self.result("Invalid image model selection.", success=False)
        state = {'cancel': asyncio.Event(), 'job_id': None, 'engine': None}
        self._manual_gen = state
        task = asyncio.create_task(self._generate_for_gallery(
            prompt, negative, state, category, orientation, model, provider_id))
        waiter = asyncio.create_task(state['cancel'].wait())
        try:
            done, _ = await asyncio.wait({task, waiter}, return_when=asyncio.FIRST_COMPLETED)
            if task in done:
                return task.result()
            # Keep new gallery jobs from reaching the engine before the interrupt.
            if state['engine']:
                await self._interrupt_backend(state)
            return {'cancelled': True}
        finally:
            waiter.cancel()
            if not task.done():
                state['cancel'].set()
            task.add_done_callback(_swallow_task_result)
            self._manual_gen = None

    @webui.route('generate_cancel', method='POST')
    async def _route_generate_cancel(self, body=None, query=None):
        """Raise the cancel flag of the manual generation in flight."""
        state = self._manual_gen
        if state is None:
            return {'cancelled': False}
        state['cancel'].set()
        return {'cancelled': True}

    @webui.route('generate_status')
    async def _route_generate_status(self, body=None, query=None):
        """Is a manual generation in flight? (lets a reloaded page resync
        its generating.. indicator)"""
        return {'running': self._manual_gen is not None}

    @webui.route('images')
    async def _route_images(self, body=None, query=None):
        """token -> metadata (prompt, seed, resolution, cfg, sampler, ...)
        plus url for every finished image. self-healing: tokens come from
        the image files themselves; each one is decorated by its
        <token>.json sidecar, with the legacy sd_manifest.json filling in
        whatever the sidecar lacks (pre-sidecar images)."""
        images = {}
        pending_thumbs = []
        try:
            legacy = self._load_manifest()
            thumbs_dir = self._thumbs_dir()
            for fname in sorted(os.listdir(self.output_dir)):
                stem, ext = os.path.splitext(fname)
                if ext.lower() != '.png':
                    continue
                token = self._stem_token(stem)
                if not token:
                    continue
                full_path = os.path.join(self.output_dir, fname)
                if os.path.getsize(full_path) == 0:
                    continue  # placeholder for a generation still running
                entry = dict(legacy.get(token) or {})
                try:
                    with open(os.path.join(self.output_dir, stem + '.json')) as f:
                        sidecar = json.load(f)
                    if isinstance(sidecar, dict):
                        entry.update(sidecar)
                except Exception:
                    pass  # a missing/broken sidecar just decorates less
                if entry.get('category'):
                    # a sidecar scanned here may know a category the
                    # registry has not met yet (folder edited externally)
                    self._categories.add(str(entry['category']))
                entry['url'] = '/ext-assets/stable_diffusion/gen/{}.png'.format(stem)
                thumb_file = os.path.join(thumbs_dir, f"{stem}.webp")
                if os.path.isfile(thumb_file):
                    entry['thumb_url'] = '/ext-assets/stable_diffusion/thumbs/{}.webp'.format(stem)
                else:
                    pending_thumbs.append((token, full_path, stem))
                entry['name'] = self._display_name(entry.get('name'))
                images[token] = entry
        except Exception:
            pass
        if pending_thumbs:
            # Build up to 24 missing thumbnails in a worker thread so the gallery opens fast.
            def _build_batch(batch):
                built = {}
                for tok, src_path, key in batch:
                    url = self._ensure_thumbnail_sync(src_path, key)
                    if url:
                        built[tok] = url
                return built
            built_map = await asyncio.to_thread(_build_batch, pending_thumbs[:24])
            for tok, t_url in built_map.items():
                if tok in images:
                    images[tok]['thumb_url'] = t_url
        edit_directory = self._get_output_dir()
        same_directory = os.path.realpath(self.output_dir) == os.path.realpath(edit_directory)
        generated_names = {entry["url"].rsplit("/", 1)[-1] for entry in images.values()} if same_directory else ()
        legacy_pending = []
        for image in self._recent_images((edit_directory,), 100, exclude=generated_names):
            filename = image["filename"]
            token = "file-" + hashlib.sha256(filename.encode()).hexdigest()[:20]
            item = {
                "url": self._view_url(filename), "name": filename,
                "date": image["modified"], "legacy_file": True,
            }
            thumb_file = os.path.join(self._thumbs_dir(), f"{token}.webp")
            if os.path.isfile(thumb_file):
                item["thumb_url"] = f"/ext-assets/stable_diffusion/thumbs/{token}.webp"
            else:
                legacy_pending.append((token, image["path"], token))
            images[token] = item
        if legacy_pending:
            def _build_legacy(batch):
                built = {}
                for tok, src_path, key in batch:
                    url = self._ensure_thumbnail_sync(src_path, key)
                    if url:
                        built[tok] = url
                return built
            built_legacy = await asyncio.to_thread(_build_legacy, legacy_pending[:24])
            for tok, t_url in built_legacy.items():
                if tok in images:
                    images[tok]['thumb_url'] = t_url
        return {'images': images, 'categories': self._image_categories()}

    @webui.route('meta_update', method='POST')
    async def _route_meta_update(self, body=None, query=None):
        """Rename an image or move it to another category.

        Body: {token, name?, category?} - exactly these two fields are
        ever touched: prompt, seed and the rest of the recipe stay the
        engraved truth. Rewrites the sidecar atomically (creating one for
        pre-sidecar images), renames the files so their <slug> keeps
        echoing the picture's current name, and broadcasts sd_image_meta
        so every open tab repaints: modal rows, wall tiles and the
        category dropdowns."""
        body = body or {}
        token = str(body.get('token') or '').strip().lower()
        if not self.TOKEN_RE.match(token):
            return self.result('No image with that token.', success=False)
        base = self._base_for_token(token)
        if base is None:
            return self.result('No image with that token.', success=False)
        if 'name' not in body and 'category' not in body:
            return self.result('Nothing to update.', success=False)
        meta = {}
        try:
            with open(os.path.join(self.output_dir, base + '.json')) as f:
                data = json.load(f)
            if isinstance(data, dict):
                meta = data
        except Exception:
            pass  # pre-sidecar image: this edit writes its first sidecar
        if 'name' in body:
            meta['name'] = ' '.join(str(body.get('name') or '').split())[:120]
        if 'category' in body:
            meta['category'] = self._clean_category(body.get('category'))
        # the files keep echoing the name: slide <slug>.<token>.* to its
        # new slug (or down to a bare <token> when the name became blank)
        slug = self._slugify(meta.get('name'))
        new_base = slug + '.' + token if slug else token
        if new_base != base and not os.path.exists(
                os.path.join(self.output_dir, new_base + '.png')):
            try:
                os.replace(os.path.join(self.output_dir, base + '.png'),
                           os.path.join(self.output_dir, new_base + '.png'))
            except OSError:
                new_base = base  # the move was refused: stay where we are
            else:
                try:
                    os.remove(os.path.join(self.output_dir, base + '.json'))
                except OSError:
                    pass
        self._record_image(new_base, meta)
        # the announced entry carries everything the views know this image
        # by: legacy manifest fields first, the fresh sidecar over them
        entry = dict(self._load_manifest().get(token) or {})
        entry.update(meta)
        entry['url'] = '/ext-assets/stable_diffusion/gen/{}.png'.format(new_base)
        entry['name'] = self._display_name(entry.get('name'))
        try:
            await self.channel.websocket_manager.broadcast({
                'type': 'sd_image_meta', 'token': token, 'meta': entry})
        except Exception:
            pass  # the frontend map refresh picks it up
        return {'success': True, 'meta': entry}

    @webui.route('favorite', method='POST')
    async def _route_favorite(self, body=None, query=None):
        """Star an image as a favorite, or un-star it: {token, favorite}.

        The flag lives in the sidecar next to the rest of the picture's
        story (absent means not starred, so un-favoriting keeps the
        sidecar clean). Announces sd_image_meta so every open tab
        repaints its lightbox star, wall badges and favorites view live."""
        body = body or {}
        token = str(body.get('token') or '').strip().lower()
        if not self.TOKEN_RE.match(token):
            return self.result('No image with that token.', success=False)
        base = self._base_for_token(token)
        if base is None:
            return self.result('No image with that token.', success=False)
        meta = {}
        try:
            with open(os.path.join(self.output_dir, base + '.json')) as f:
                data = json.load(f)
            if isinstance(data, dict):
                meta = data
        except Exception:
            pass  # pre-sidecar image: starring writes its first sidecar
        want = bool(body.get('favorite'))
        if want:
            meta['favorite'] = True
        else:
            meta.pop('favorite', None)
        self._record_image(base, meta)
        entry = dict(self._load_manifest().get(token) or {})
        entry.update(meta)
        entry['url'] = '/ext-assets/stable_diffusion/gen/{}.png'.format(base)
        entry['name'] = self._display_name(entry.get('name'))
        try:
            await self.channel.websocket_manager.broadcast({
                'type': 'sd_image_meta', 'token': token, 'meta': entry})
        except Exception:
            pass  # the frontend map refresh picks it up
        return {'success': True, 'favorite': want}

    @webui.route('delete_image', method='POST')
    async def _route_delete_image(self, body=None, query=None):
        """Delete an image for good: its png and its sidecar, whatever
        slug their filename carries.

        Body: {token}. Announces sd_image_gone so every open tab prunes
        the tile from its wall right away."""
        body = body or {}
        token = str(body.get('token') or '').strip().lower()
        if not self.TOKEN_RE.match(token):
            return self.result('No image with that token.', success=False)
        base = self._base_for_token(token)
        if base is None:
            return self.result('No image with that token.', success=False)
        for ext in ('.png', '.json'):
            try:
                os.remove(os.path.join(self.output_dir, base + ext))
            except FileNotFoundError:
                pass
            except Exception as e:
                return self.result('Could not delete: {}'.format(e), success=False)
        self._remove_thumbnail_quiet(base)
        try:
            await self.channel.websocket_manager.broadcast({
                'type': 'sd_image_gone', 'token': token})
        except Exception:
            pass  # the frontend map refresh picks it up
        return {'success': True}

    def _resolve_gallery_items(self, tokens: list, filenames: list) -> list[tuple[str, str, str, str]]:
        """Resolve tokens and legacy filenames to (key, abs_path, download_name, thumb_key)."""
        resolved = []
        seen_paths = set()
        for raw_token in (tokens or []):
            token = str(raw_token or '').strip().lower()
            if not self.TOKEN_RE.match(token):
                continue
            base = self._base_for_token(token)
            if not base:
                continue
            full_path = os.path.join(self.output_dir, base + '.png')
            if os.path.isfile(full_path) and full_path not in seen_paths:
                seen_paths.add(full_path)
                resolved.append((token, full_path, base + '.png', base))
        edit_dir = os.path.realpath(self._get_output_dir())
        for raw_name in (filenames or []):
            safe_name = os.path.basename(str(raw_name or '').replace('\\', '/')).strip()
            if not safe_name:
                continue
            candidate = os.path.realpath(os.path.join(edit_dir, safe_name))
            if not candidate.startswith(edit_dir + os.sep) or not os.path.isfile(candidate):
                continue
            if candidate not in seen_paths:
                seen_paths.add(candidate)
                file_token = "file-" + hashlib.sha256(safe_name.encode()).hexdigest()[:20]
                resolved.append((file_token, candidate, safe_name, file_token))
        return resolved

    @webui.route('delete_batch', method='POST', admin_only=True)
    async def _route_delete_batch(self, body=None, query=None):
        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-16 15:42 +08:00 harness:Antigravity
        body = body if isinstance(body, dict) else {}
        tokens = body.get('tokens') if isinstance(body.get('tokens'), list) else []
        filenames = body.get('filenames') if isinstance(body.get('filenames'), list) else []
        items = self._resolve_gallery_items(tokens, filenames)
        if not items:
            return self.result('No matching images selected.', success=False)
        deleted_tokens = []
        for token, full_path, _dl_name, thumb_key in items:
            try:
                os.remove(full_path)
                if not token.startswith('file-'):
                    sidecar = os.path.join(self.output_dir, thumb_key + '.json')
                    if os.path.exists(sidecar):
                        os.remove(sidecar)
                self._remove_thumbnail_quiet(thumb_key)
                deleted_tokens.append(token)
            except OSError:
                continue
        if deleted_tokens:
            try:
                await self.channel.websocket_manager.broadcast({'type': 'sd_gallery_refresh'})
            except Exception:
                pass
        return {'deleted': deleted_tokens, 'count': len(deleted_tokens)}

    @webui.route('download_zip', method='POST', admin_only=True)
    async def _route_download_zip(self, body=None, query=None):
        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-16 15:42 +08:00 harness:Antigravity
        body = body if isinstance(body, dict) else {}
        tokens = body.get('tokens') if isinstance(body.get('tokens'), list) else []
        filenames = body.get('filenames') if isinstance(body.get('filenames'), list) else []
        items = self._resolve_gallery_items(tokens, filenames)
        if not items:
            return self.result('No matching images selected.', success=False)
        if len(items) > 100:
            return self.result('Select at most 100 images per ZIP download.', success=False)

        def _pack_zip():
            buf = io.BytesIO()
            used_names = set()
            with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_STORED) as archive:
                for _token, full_path, dl_name, _thumb_key in items:
                    arc_name = dl_name
                    stem, ext = os.path.splitext(dl_name)
                    suffix = 2
                    while arc_name in used_names:
                        arc_name = f"{stem}_{suffix}{ext}"
                        suffix += 1
                    used_names.add(arc_name)
                    archive.write(full_path, arcname=arc_name)
            return buf.getvalue()

        zip_bytes = await asyncio.to_thread(_pack_zip)
        return Response(
            zip_bytes,
            media_type='application/zip',
            headers={
                'Cache-Control': 'private, no-store',
                'X-Content-Type-Options': 'nosniff',
                'Content-Disposition': 'attachment; filename="gallery_images.zip"',
            },
        )

    @webui.route('resolution')
    async def _route_resolution(self, body=None, query=None):
        """Current resolution tier for the gallery quick-setting."""
        raw = str(self.config.get('resolution') or 'SD').upper().strip()
        return {'resolution': raw if raw in self.RESOLUTION_TIERS else 'SD'}

    @webui.route('resolution_set', method='POST')
    async def _route_resolution_set(self, body=None, query=None):
        """Quick-set the resolution tier from the gallery header: {tier}.

        In-memory only: the next generation uses it right away, while the
        settings page keeps whatever is actually saved on disk."""
        body = body or {}
        tier = str(body.get('tier') or '').upper().strip()
        if tier not in self.RESOLUTION_TIERS:
            return self.result("Unknown resolution tier '{}'.".format(tier), success=False)
        self.config.set('resolution', tier)
        return {'resolution': tier}

    @core.module.command('sd_status', help='Checks if the image backend is reachable')
    async def sd_status_command(self, args):
        backend = (self.config.get('backend') or 'sdcpp').lower()
        if backend == 'mock':
            return "The offline image backend is ready."
        if backend == 'selected_provider':
            try:
                endpoint, key = self._selected_image_endpoint()
                result = await self.manager.API.test_provider_connection(endpoint, key or "")
            except Exception as error:
                return f"Selected image provider is unavailable: {error}"
            return "Selected image provider is reachable." if result.get("success") else "Selected image provider did not answer /models."
        base = self._base_url()
        probes = {
            'sdcpp': base + '/sdcpp/v1/capabilities',
            'a1111': base + '/sdapi/v1/options',
            'sdnext': base + '/sdapi/v1/options',
            'openai': base + '/v1/models',
            'thenoise': base + '/health',
        }
        probe = probes.get(backend)
        if probe is None:
            return "Unknown backend '{}'.".format(backend)
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
                async with session.get(probe) as resp:
                    resp.raise_for_status()
                    try:
                        info = await resp.json()
                    except Exception:
                        info = '(no json)'
            return 'SD backend ({}) is online: {}'.format(backend, info)
        except Exception as e:
            return 'SD backend is offline or unreachable: {}'.format(str(e))
