# Our edits

What this fork (Aegis) changes compared to [upstream OpenLumara](https://github.com/Rose22/openlumara).
Read it before merging upstream, so our edits survive and nothing gets added twice.

**Compared on 2026-12-25**

| | |
|---|---|
| Ours | `dev` after `a31d6171` |
| Upstream | `upstream/dev` at `755e74c0`, fully merged. This is the branch we merge. `upstream/main` is older and already inside it |
| Upstream files we changed or added | 160 (+11,483 / −2,296 lines), without this file |
| `user_modules/` | All ours. None of it exists upstream, but it [runs there too](#on-the-original-openlumara) |

**Contents**

1. [Merging upstream](#1-merging-upstream)
2. [Do not add these back](#2-do-not-add-these-back)
3. [Files that conflict most](#3-files-that-conflict-most)
4. [What we added, by feature](#4-what-we-added-by-feature)
5. [Behaviour we changed on purpose](#5-behaviour-we-changed-on-purpose)
6. [File by file](#6-file-by-file)
7. [user_modules](#7-user_modules)
8. [Known gaps](#8-known-gaps)
9. [Keeping this file current](#9-keeping-this-file-current)

## 1. Merging upstream

**Before**

```
git fetch upstream
git log --oneline dev..upstream/dev
git diff --stat dev...upstream/dev
```

Compare the changed files with [section 6](#6-file-by-file). A file that isn't listed there is unmodified, so upstream's version is safe to take.

**Merge**

```
git merge --no-ff upstream/dev
```

- For each conflict, check [section 2](#2-do-not-add-these-back) and [section 3](#3-files-that-conflict-most) first.
- A merge without conflicts can still be wrong. Look for a feature that now exists twice, or a call to something we renamed or moved.
- If upstream builds something we already have, prefer upstream's version. Port over only what ours does better, then delete ours and update this file.
- Write each conflict and how it was resolved in the merge commit message.

**After: did we drop any upstream code?**

```
git diff upstream/dev dev -- . ":!user_modules"
```

Every removed (`-`) line should be explained by this file. Skipping this check once cost us the Characters panel's scrolling: merge `1f5ba819` dropped 13 lines of `sidebar.css`, and nobody noticed for two weeks.

**After: try it**

- [ ] Python compiles, every JS file parses, every template loads, no conflict markers remain
- [ ] Open a chat, send a message, stop it halfway, regenerate it
- [ ] Send a second message while the first is still running (queue)
- [ ] Attach a file and send it
- [ ] Switch model and thinking effort from the message box
- [ ] Settings → API lists providers and models, and saving keeps them. A model typed in by hand survives **Refresh**
- [ ] Gallery opens, and an image generates
- [ ] Phone width: all sidebar tabs fit, back leaves Pi and Monitoring, the sidebar closes after picking a chat
- [ ] Pi Coder, Documents and Monitoring open and close
- [ ] Ask for a chart, then for a change to it: the second run still has the data. Stop a slow run: the variables are still there
- [ ] Open an HTML artifact with a script error: the panel shows it, **Fix with AI** fills the message box, and the older version can be restored
- [ ] iPhone and iPad: open a long chat, wait a second, then swipe up quickly five times. It doesn't stop at "Older messages" (dozens of nonstop swipes can still get there before the next page), and the text never jumps when older messages load
- [ ] Switch quickly between two long chats, then scroll up: older messages still load
- [ ] PC: spin the mouse wheel up fast in a long chat. No leaps, and the scrollbar doesn't change size wildly
- [ ] Close the thinking box while the AI is still thinking: no empty space stays below it
- [ ] Send a picture with a question that needs many tools: once the steps fold, no more than a third of the screen stays empty, the chat doesn't go down and up at every step, and the question pinned at the top shows the file name instead of the picture
- [ ] Phone: drag the chat up slowly while a long reply comes in. The page never pulls back against your finger. Merge `8250428a` silently broke this: upstream took `x-auto-scroll` off `#messages`, and our touch check lived in that directive
- [ ] Two devices open: pick a model on one, the other shows it at once
- [ ] Type a draft, switch chats and refresh: the draft and the open chat are still there, and a new chat gets a short name after its first reply
- [ ] Settings → Phone Alerts opens, **Send a test** arrives, and a reply that finishes while the page is closed sends an alert

## 2. Do not add these back

We replaced or removed these. A merge can bring upstream's version back beside ours.

| Upstream has | We use instead |
|---|---|
| Global model settings: `max_output_tokens`, `max_messages`, `evict_block`, `use_developer_role`, `custom_fields`, `temperature`, `reasoning_effort` | The same settings on each model, under `api.providers`. Read them with `API.get_model_option()` |
| `/api/models` and `/api/model/set` in `routes/settings.py` | `routes/models.py` |
| `/api/system/entry_update` | `/api/libraries/update`. The similar `/api/system/entry_updates` only lists updates and stays |
| Update script run separately in `routes/system.py` and `modules/updater` | `manager.run_update_script()` with one shared `manager.update_lock` |
| `setModelCommand()` and `settings.cachedModels` in the command palette | The `modelManager` store in `components/model_switcher.js` |
| `pendingAsk`, `confirmQueue`, `pendingWizard` stored separately in the stream store | One list, `pendingPrompts`, holding prompts for every chat. The old names still work but are read-only, so don't assign to them |
| `streamFinalizing` in `services/websockets.js` | `finalizingGeneration` |
| Uploads sent as base64 over the WebSocket | HTTP uploads in `routes/uploads.py`. The message carries `upload_ids` |
| `queue_ready_signal()`, `send_ready_signal()` and `webui_ready` in `ws_manager.py` | Nothing. `connect()` already sends `ready` |
| `command_is_temporary()` in `core/module.py` | `_is_temporary` on the command itself, read in `core/commands.py` |
| `olderTriggerPx` and `olderPrefetchPx` in `stores/chat.js` | The loading distances on `.older-turns` in `chat/index.html` |
| Logout code copied into the sidebar and palette | `logoutWebUI()` in `services/api.js` |
| `.init()` calls on each store in `init.js` | Nothing. Alpine runs `init()` when a store is registered |
| `_advance_recurring_to_future` in the scheduler | Missed recurring jobs are caught up once |
| `on_system_prompt` in `modules/shell` | Nothing. Upstream's version builds text but never returns it |

Our own old features that must stay gone:

- **`ask_user` module:** replaced by upstream's `ui` module.
- **`image_tools` module:** merged into Stable Diffusion. The `/api/ext/image_tools/` address still works, so images in old chats load.
- **Research, Artifacts and Analyst panels or sidebar buttons:** Documents is the one library for all of them.
- **Extensions button in Pi's message box:** it lives at the bottom of the project list only.
- **Floating sidebar button:** upstream's mobile header has a back button.
- **`image_edit_model` setting:** nothing ever used it.
- **One-time upgrades of old configs** (`image_tools`, `ask_user`, `extra_allowed_origins`, old theme names): every install we have is past them.
- **`/api/model/toggle`:** models are switched on and off through `/api/provider/model/update`.
- **Animated backgrounds in core** (`theme_effects.js`, `effects.css`, `data-theme-mode` in `stores/theming.js`): the `extra_themes` module draws them, and each module that needs the light or dark mode sets `data-theme-mode` itself.
- **`above_settings` slot in `modals/settings/modules.html`:** the puppet preview uses upstream's `settings_page` slot.
- **`published_documents` copies in Documents:** chat cards open the file or its history.
- **`/humanize` command and Humanizer's text completion settings:** commands lose quotation marks and line breaks, and fail on an apostrophe. The page and the AI tool work with any chat model.
- **`chat_extras` module:** drafts, reopening the last chat, AI chat names and the phone chat menu are part of the WebUI now.

## 3. Files that conflict most

| File | How to resolve |
|---|---|
| `channels/webui/assets/js/services/websockets.js` | Upstream only updates stream state for the chat being viewed. Keep that check, with our queue handling inside it. Keep our `stream_complete` block, plus upstream's `clearChatPeek` |
| `channels/webui/assets/js/stores/chat.js` | Keep our guards against late replies from another chat, and our `send()` with uploads. New chat must also clear upstream's multi-select |
| `channels/webui/assets/js/stores/stream.js` | Keep both: our queue and tok/s, upstream's peek and scroll settings |
| `channels/webui/assets/js/renderers/markdown.js`, `channels/webui/assets/js/directives/markdown.js` | Keep our `replaceHtml()` where upstream has `el.innerHTML = html`, or pictures load again for every word and the text jumps. Upstream's code-block scroll restore comes after it |
| `channels/webui/ws_manager.py` | Ours holds the message queue. Add upstream's new events around it. `unregister_stream()` must still call `chat_namer.start()`. Both `stream_status` messages carry `model` |
| `channels/webui/templates/chat/input.html` | Ours has the model and effort pickers. Button order is upstream's: stop, then send last |
| `channels/webui/templates/chat/index.html`, `channels/webui/templates/chat/header.html` | Our desktop header, upstream's mobile header. Each is hidden on the other size |
| `channels/webui/assets/css/sidebar.css` | Keep our tab shrinking for phones and our colours for `.item.active` |
| `core/api.py` | Mostly rewritten here. Port upstream's fix by hand instead of taking the block |
| `core/chat.py`, `core/toolcalls.py` | Keep our cancel handling and the `tools=` argument through every stream call. In the error check of `toolcalls.py`, keep our retry without pictures and the saved text around upstream's `throw_stream_error()` |
| `core/config.py` | Keep the removed global model settings removed. If upstream changes the default of one, change it in `core/context.py` or `core/api.py` and in the placeholder in `settings/api.html` |

If upstream moves an extension slot, move the matching template in our user modules too. This happened once: our output cards moved to `chat/message_timestamp.html`.

## 4. What we added, by feature

| Feature | Main files | Commits |
|---|---|---|
| Several AI providers, settings per model | `core/api.py`, `core/config.py`, `channels/webui/routes/models.py`, `channels/webui/templates/modals/settings/api.html`, `modules/models` | `7e7b51f1` `4ff3e7b0` `4d7251cc` `76956cce` |
| Model and effort pickers in the message box | `components/model_switcher.js`, `chat/input.html`, `chat/input.css` | `177ca754` `00a387be` `2bb10122` |
| Message queue with Send Now | `ws_manager.py`, `routes/ws.py`, `stores/stream.js`, `chat/queue.html` | `b7e6dbfd` `39b1a413` `92e15e2e` |
| Uploads with progress and retry | `routes/uploads.py`, `stores/upload.js`, `chat/upload.html` | `50301dd6` |
| Live tok/s, prompt speed, cache hit rate | `core/api.py`, `core/chat.py`, `stores/stream.js`, `chat/header.html`, `chat/context_pill.html` | `3ebb3c2e` `162d2132` `0ed50352` |
| Image generation and editing | `modules/stable_diffusion`, `custom_tool_views/image_tools.js` | `bda4e7e5` `caa53561` |
| Image viewer in chat, gallery select, delete and zip | `stores/image_viewer.js`, `sd_images.js` | `b7e6dbfd` `39b1a413` |
| Tools can show images to the model | `core/toolcalls.py`, `core/chat.py`, `core/context.py` | `45324f02` |
| Stop cancels a running tool at once | `core/chat.py`, `core/toolcalls.py` | `9bb02db7` |
| Repair of chats with unfinished tool calls | `core/context.py` | `bbe4e0ca` |
| llama-swap: load banner hidden, one retry after a model swap | `core/api.py` | `d9326543` `59b37a05` |
| Questions answered in the chat they came from | `channels/webui/channel.py`, `services/prompt_forms.js` | `069b8034` |
| Themed login page (the animated backgrounds are in the `extra_themes` module) | `stores/theming.js`, `login.html` | `016cfeaa` `329ac8d4` `1a193fc5` |
| Aegis name and icons | See [Aegis rename](#aegis-rename) | `b99a9faf` `08a11a28` `4a1e2340` |
| Draft per chat, reopens the chat after a refresh, chat name and finished replies in the browser tab | `chat_session.js`, `init.js` | after `650e1d3a` |
| The AI names new chats | `chat_names.py`, `ws_manager.py`, `channel.py` (`ai_chat_names`) | after `650e1d3a` |
| Phone chat menu | `components/chat_menu.js`, `chat/chat_menu.css`, `chat/mobile_header.html` | after `650e1d3a` |
| Phone fixes: sidebar, back button, tabs | `alpine-collapse.min.js`, `init.js`, `sidebar.css` | `88621129` `e1575407` `82fef6fc` |
| Steady chat scrolling | `hold_place.js`, `base/ios_scroll.css`, `base/content_visibility.css`, `stores/ui.js` (`chatSettled()`, `watchUserScrolling()`, `_springTop()`), `stores/chat.js`, `directives/markdown.js` (`replaceHtml()`), `chat/index.html` | after `b735edee`, `87fece51`, `b96d7ce6`, `154642b6`, `2c33cb53` |
| Every device shows the model in use | `ws_manager.py` (`selected_model()`), `routes/models.py`, `services/websockets.js`, `components/model_switcher.js` (`showSelected()`) | after `b735edee` |
| Safer updates from Settings | `update.sh`, `update.bat`, `core/manager.py`, `routes/system.py` | |
| Bug fixes across the fork | API, models, images, Pi Coder, queue | `08e2067e` |

### Aegis rename

Only text people see says Aegis. Folder names, config keys, module names, routes and the `X-OpenLumara` header keep the upstream name, so configs and scripts keep working. On a merge, keep our wording and take everything else.

Where the name appears: `api_bridge`, `cli`, `matrix`, `ntfy` and `webui` channels, `core/manager.py`, `auto_backup`, `docs`, `http`, `stable_diffusion` and `updater` modules, `routes/system.py`, `settings_structure.py`, `services/websockets.js`, `stores/notify.js`, `stores/system.js`, `utils/command_registry.js`, `settings/updates.html`, `html_preview.html`, `index.html`, `login.html`, `pwa/manifest.json`, and the icons.

## 5. Behaviour we changed on purpose

These look like small differences, but taking upstream's line changes how the app behaves.

| Area | Upstream | Ours |
|---|---|---|
| API bridge | Key optional | Key required by default |
| Telegram | Pairing code works anywhere | Private chats only |
| Matrix | Announcements go to every room | Sent only when exactly one room is joined |
| Discord | Messages without a mention kept in a tracker | Merged into the chat history |
| Shell and Host Shell confirmation | Any truthy answer | Must be exactly `True` |
| Backups | Keep 12 | Keep all (0) |
| Proxy headers | Trusts all allowed domains | Trusts loopback only, or the environment setting |
| WebUI security headers | | Also allow Google Fonts and blob fonts |
| Provider and model routes | | Admin only |
| Generated images | | Need login |
| Self update | Pull | Fast-forward only. Stops with a note if the branches diverged |
| Deleting a chat | Always | Refused while it is replying |
| Scheduled jobs | Can use scheduler tools | Scheduler tools blocked inside a job |
| Module assets | Plain address | Adds `?v=<modified time>` |
| Page refresh | Always the start page, `chat.load()` forgets the last chat | Reopens the chat, done by `chat_session.js` |
| Alerts while the page is closed | None, a popup only on an open page | Web Push to phones and PCs, sent by `phone_alerts` |
| Chat names | First 100 characters of the first message | The same, then the AI writes a short one, done by `chat_names.py`. Off with `ai_chat_names` |
| System prompt of an open chat | Frozen until a new chat | Made again when the model changes, so the AI knows its own name |
| Frosted bars in the chat | Blurred on every device | Solid on iPhone and iPad, where text flickers behind a blur |

## 6. File by file

Every upstream file we touch. **New** means we added the file.

### Root (`./`)

| File | What we changed |
|---|---|
| `.gitattributes` | LF line endings for `modules/shell/*.sh` |
| `.gitignore` | `user_modules/` is tracked. Ignores `.config_comment_state.json` |
| `AGENTS.md` | Personal fork policy at the top, with a pointer to this file. Agents may edit `core/` |
| `README.md`, `.github/images/` | Rewritten for Aegis, with our own pictures. They were taken on a test copy with made-up chats, so never use real ones: this repository is public. Keep ours |
| `HOW_TO_SETUP.md` | New, ours. The full setup guide, written so that an AI can follow it. Update it when a setting, a module or its needs change, also after a merge. It is public too: example addresses only |
| `requirements.txt`, `pyproject.toml` | `pypdf` 6.21.4 instead of 6.21.2, which hangs on some broken PDFs. Take upstream's version once it is as new |
| `update.sh` | Fast-forward only, stops on failure, loads `tools/venv.sh` after the pull |
| `update.bat` | Same as `update.sh` |

### Core (`core/`)

| File | What we changed |
|---|---|
| `api.py` | Largest edit. Providers, models typed in by hand (`typed`, kept by a refresh), per-model options, image models, effort, context detection. Address and key come from the active model's provider. Server-measured speed. Router loading and retry. One request slot handles concurrency |
| `channel.py` | `on_ask`, `on_form`, `on_wizard`, `on_confirm` exist for type checking only, because modules detect them by presence. `_apply_request_tool_policy()` decides which tools one request may use |
| `chat.py` | Cancel of the running turn and tool. One-time tool images. Cache and speed records. User's message shows before the server connects. `tools=` passed through streams. Remembers which model the frozen prompt was made for. A command ends with a `token_usage` event, so the context meter is right after `/compress` |
| `chats.py` | Checks custom chat IDs. `get_focused()` returns the chat of the running tool |
| `commands.py` | `/new` stays out of the old chat. `/stop` stops only its own chat. `/prompt` knows its chat. Shell commands pick `shell` over `host_shell`. `/compact` is the same as `/compress`, which no longer queues a "Compressing.." line that only showed up afterwards |
| `config.py` | Provider settings added, global model settings removed. Safer comment saving |
| `context.py` | Limits per model. The default of 1000 messages is upstream's, theirs is in `config.py`. Repairs unfinished tool calls. Compression can use its own model. Without one, it sends the chat's own tools and keeps the frozen system prompt until the summary is stored, so the server reuses what it already read. Upstream resets the prompt first. If the model calls a tool instead, `_request_summary()` is asked again without tools |
| `manager.py` | `update_lock`, `run_update_script()`. Removing a module keeps packages others still need |
| `module.py` | `current_tool_channel` and `current_tool_chat`. Our user modules depend on both |
| `module_manager.py` | `skills_root()`. `update_entry()` installs packages itself |
| `modules.py` | Uninstall hook runs before packages are removed. `_deps_of_enabled` removed |
| `processors.py` | Checks what a module's `on_upload` returns |
| `storage.py` | `_storage_open()` writes to `<file>.tmp` and swaps it in when complete, so a crash can't empty a chat or the settings. Every store saves through it, so keep our writing part on a merge. Also saves notes in a category called `notes`, which upstream loses |
| `sysprompt.py` | The frozen prompt is only reused for the model it was made for |
| `tool_loader.py` | `limit_tools()` and `tools_for_request` limit what a request may call. `_preflight_args()` only mentions `tools_load` when it exists |
| `toolcalls.py` | Rechecks tool permission per call. Closes every pending call on cancel. A reply that fails after a tool keeps the text it had. `_images` results shown to the model once. `encode_result()` cuts results over 50,000 characters (less for models with a small context), keeping the start and end, and sends Chinese as plain text instead of `\u4f60` codes, in the model's own arguments too. Arguments go through `_preflight_args()` first, so the model gets a clear error and numbers sent as text work |

### Channels (`channels/`)

| File | What we changed |
|---|---|
| `api_bridge/channel.py` | Key required by default, stricter request checks |
| `cli/channel.py` | Yes/no prompt that treats Ctrl-C as no. Context limit from the active model |
| `discord_bot/channel.py` | Messages without a mention join the chat history |
| `matrix/channel.py` | Announcements only with exactly one joined room |
| `ntfy/channel.py` | Aegis title |
| `telegram/channel.py` | Pairing in private chats only |

### WebUI server (`channels/webui/`)

| File | What we changed |
|---|---|
| `api.py` | Help text |
| `channel.py` | Title, header and `ai_chat_names` settings, stricter origin check, 16 MB WebSocket limit, prompts sent to the right chat, upload clean-up |
| `chat_names.py` | **New.** Asks the active model for a short name after the first reply. Uses `API._post_chat_completion()` and the automatic title rule in `core/messages.py` |
| `chat_ops.py` | No delete while replying. Clears the queue |
| `server.py` | Admin-only list, security headers, image caching and login, `image_tools` alias, raw file responses, registers our two route files |
| `settings_structure.py` | Aegis name |
| `ui_extensions.py` | `?v=<modified time>` on module assets |
| `utils.py` | `asset_version()` |
| `ws_manager.py` | The message queue, and `start_stream()` reworked around it. Starts the naming when a reply ends. `selected_model()` goes out with every `stream_status` |
| `routes/chats.py` | Error when a delete fails |
| `routes/libraries.py` | Uses the shared update lock |
| `routes/models.py` | **New.** Provider and model API. Tells every open page when the model or its options change |
| `routes/pages.py` | Asset version, login tied to the current password |
| `routes/pwa.py` | SVG and maskable icons |
| `routes/settings.py` | Model routes moved out. Saving keeps live provider and image values |
| `routes/system.py` | Updates through the manager. Update all does the app first, then modules, with one restart |
| `routes/themes.py` | Theme list is never cached |
| `routes/uploads.py` | **New.** File uploads, 50 MB, kept 30 minutes |
| `routes/ws.py` | Queue messages, `upload_ids`, instant stop, regenerate checks |
| `favicon.svg` | **New.** Aegis helmet for browser tabs, drawn simple for tiny sizes |
| `icon-maskable-512.png` | **New.** Aegis helmet for phones, full square so iOS and Android can round it |
| `pwa/favicon.ico` | Aegis helmet, from `favicon.svg` |
| `pwa/icon.svg` | **New.** The full helmet drawing the PNG icons are made from. Not served |
| `pwa/icon-192.png` | Aegis helmet for the PC app and login page |
| `pwa/icon-512.png` | Aegis helmet for the PC app |
| `pwa/manifest.json` | Aegis name, colours and icons. Raise `?v=` here, in `index.html` and in `login.html` when an icon changes |

### WebUI scripts (`channels/webui/assets/js/`)

| File | What we changed |
|---|---|
| `chat_session.js` | **New.** Drafts, the last chat, the browser tab. Needs `loadChat()` to set `selectedChat` before its first `await`, `user_input`, `headerTitle()`, `streamingChatIds` and the `chat-deleted` event |
| `hold_place.js` | **New.** Keeps your place when something above it changes size. Runs on every iPhone and iPad, and where the browser can't do it itself (`overflow-anchor`). Holds the part of a reply you are reading, so a picture above it can load. Needs `#messages`, `.turn`, `.message-wrapper.user`, `.agent-chain`, `.content`, `.older-turns` and `ui.browserHoldsPlace` |
| `init.js` | Back-swipe guard acts only on the first history entry. Header height. Registers the image viewer. Calls `resumeChatSession()` right after `chat.load()`; `phone_alerts` relies on that order |
| `multiline_input.js` | Detects extra lines from the text itself |
| `new_tab_links.js` | **New.** Links that lead out of the app open in a new tab, wherever they are. `#` links, downloads and links with their own `target` are left alone |
| `components/chat_menu.js` | **New.** Phone chat menu |
| `components/command_palette.js` | Loads models from `modelManager` |
| `components/model_switcher.js` | Rewritten, 47 lines upstream and about 930 here. `modelManager` store and pickers. `showSelected()` shows a switch made on another device |
| `components/settings.js` | Opens straight to a category. Knows which settings are per model |
| `components/thinking_toggle.js` | Works on the active model instead of the global setting |
| `directives/autoscroll.js` | Removes its `load` listener again |
| `directives/height_ratchet.js` | While a reply is written, closing a box by hand gives its space back (`onToggle()`), and so do steps that fold by themselves once over a third of the screen is empty (`closeEmptySpace()`). Upstream leaves the gap until the reply is done. An upstream bug, drop ours once they fix it |
| `directives/markdown.js` | Loads generated images and releases them. `replaceHtml()` moves pictures along when a reply grows, so they load once and nothing jumps |
| `keyboard_viewport.js` | Ignores page zoom, which it took for the keyboard |
| `libs/alpine-collapse.min.js` | Patched: `out()` calls its done callback. Without it the phone sidebar stays open. Patch again if upstream updates the library |
| `renderers/markdown.js` | Marks generated images so they load lazily. Its work element lives in a document of its own, in ours it would load every picture for each word |
| `renderers/custom_tool_views/image_tools.js` | **New.** Image card in chat. An `<img>` can't send our request header, so pictures from the addresses in `IMAGE_TOOL_VIEW_PATHS` are fetched, once each, two screens before you reach them, and kept 10 s after their last use. A module that serves pictures needs its address in there |
| `services/api.js` | `logoutWebUI()`. `simpleSocketSend()` returns whether it was sent |
| `services/prompt_forms.js` | Form gets its prompt passed in, so several chats can each have one |
| `services/websockets.js` | Queue, timings, `pendingPrompts`, safer end of stream. `stream_status` also brings the model. While the steps fold up at the end, `pinBottom()` leaves a chat that is still catching up to the pump |
| `stores/chat.js` | Ignores late replies from another chat. Uploads and double-send guard in `send()`. Older turns load 30 screens ahead, once the chat is shown, and unload beyond 40 while it is at rest; keep the second number larger, or they undo each other. `anchorToBottom()` starts the loading and `resetWindow()` no longer clears `_olderIntersecting`, else a quick switch between two long chats loads nothing. On iPhone and iPad they also load only at rest. A question that lets go of the top keeps its own height (`releasingPromptHeight`), it took the next one's before |
| `stores/image_viewer.js` | **New.** Full-screen images |
| `stores/notify.js` | Aegis name |
| `stores/settings.js` | Hides the `model` category, which now lives in API |
| `stores/stream.js` | Queue, tok/s and its popup, `pendingPrompts` |
| `stores/system.js` | One update path for the app and modules |
| `stores/theming.js` | Falls back when the saved theme is gone. `refreshThemeList()` |
| `stores/ui.js` | Scroll-to-bottom rewritten, stops as soon as you scroll. It follows a reply like a spring (`_springTop()`) instead of upstream's `_lerpHop()`, which starts every line with a jolt and on fast screens never quite reaches the end. `tapScrollToBottom()` for the down arrow, which also works while an iPhone is still gliding. `watchUserScrolling()` stops following a reply while a finger, a trackpad or a glide moves the chat. `chatSettled()` waits for that to end |
| `stores/upload.js` | HTTP uploads with progress and retry |
| `utils/command_registry.js` | Model commands from `modelManager`. `/clear` uses your command prefix |

### WebUI styles (`channels/webui/assets/css/`)

| File | What we changed |
|---|---|
| `login.css` | Uses the saved theme. Logo |
| `sidebar.css` | Phone tabs shrink from 44px to 28px so all fit. The open chat is mixed from the text colour, so it shows in every theme |
| `base/ios_scroll.css` | **New.** iPhone and iPad only: solid bars, and no `content-visibility` or `overflow-anchor` in the chat |
| `base/content_visibility.css` | `.turn` can't shrink. Skipped turns were squeezed to 0px, so the chat's height changed by thousands of pixels while scrolling. An upstream bug, drop ours once they fix it |
| `base/responsive.css` | Header spacing and settings toolbar on phones. 16px fields there, so iPhones don't zoom in. On touch screens a pinch or double tap no longer zooms the page (`touch-action` on `*`) |
| `chat/chat_menu.css` | **New.** Phone chat menu |
| `chat/context_pill.css` | Cache hit rate |
| `chat/custom_tool_views.css` | Image card |
| `chat/frosted.css` | Floating glass header, applied to every `<header>`. User modules must not use that tag for their own bars. Keeps the border of the open chat |
| `chat/header.css` | **New.** Desktop chat header |
| `chat/input.css` | Model and effort pickers |
| `chat/message_bubble.css` | Limits image size in replies |
| `chat/mobile_header.css` | Style of the phone menu button |
| `chat/prompt_processing.css` | Sliding bar when there is no progress figure |
| `chat/queue.css` | **New.** Message queue |
| `chat/upload.css` | Upload progress |
| `chat/window.css` | Room for the floating header. A pinned question hides its picture, which covered the reply |
| `modals/command_palette.css` | No keyboard hints on phones |
| `modals/image_viewer.css` | **New.** Full-screen images |
| `modals/model_manager.css` | **New.** Model settings |
| `modals/settings/api.css` | Providers and models page |

### WebUI templates (`channels/webui/templates/`)

| File | What we changed |
|---|---|
| `index.html` | Aegis icons, asset versions. Sidebar shows even if the floating button is off |
| `login.html` | Saved theme, `themeEffect` and `themeMode` on `<html>` for the animated themes, logo |
| `sidebar.html` | Phone sidebar closes when you tap a chat that is replying |
| `chat/combined_block.html` | Steps with an image stay open |
| `chat/context_pill.html` | Cache hit rate |
| `chat/header.html` | **New.** Desktop header with tok/s |
| `chat/html_preview.html` | Aegis name |
| `chat/index.html` | Includes the header and queue. The down arrow calls `tapScrollToBottom()`. Uses `releasingPromptHeight`. `.older-turns` loads 30 screens ahead, 600px upstream |
| `chat/input.html` | Model and effort pickers, queue text, send with files only |
| `chat/message_buttons.html` | Handles a turn with no messages yet |
| `chat/message_timestamp.html` | Handles a turn with no messages yet |
| `chat/mobile_header.html` | Phone chat menu |
| `chat/prompt_form.html` | One form per prompt |
| `chat/prompt_processing.html` | Sliding bar when there is no progress figure |
| `chat/queue.html` | **New.** Queued messages |
| `chat/tool_displays.html` | Image card |
| `chat/toolcalls.html` | Image card |
| `chat/upload.html` | Progress and retry |
| `chat/turns/assistant_history.html` | Button classes |
| `chat/turns/nested_chain.html` | Deeper nesting |
| `chat/turns/user.html` | Attachments shown by type |
| `modals/image_viewer.html` | **New.** Full-screen images |
| `modals/index.html` | Includes the image viewer |
| `modals/settings/api.html` | **New.** Providers and models page |
| `modals/settings/appearance.html` | Reloads the theme list when opened |
| `modals/settings/fields.html` | Model refresh button is off while loading |
| `modals/settings/index.html` | Shows the API page |
| `modals/settings/sidebar.html` | No `model` category. Uses `logoutWebUI()` |
| `modals/settings/updates.html` | Aegis name |

### Built-in modules (`modules/`)

| File | What we changed |
|---|---|
| `auto_backup/module.py` | Keeps all backups by default. Skips a file that disappears while the backup runs, and `node_modules` folders |
| `calendar/module.py` | Date ranges respect time zones |
| `characters/module.py` | Works when no chat is open |
| `characters/webui/assets/js/characters.js` | Ignores late replies |
| `coder/module.py` | Sandbox path fixes. The separate-sandbox note shows only when it is true |
| `docs/module.py` | Aegis in its description |
| `file_manager/module.py` | Checks file size before reading |
| `host_shell/module.py` | Strict confirmation, timeout |
| `http/module.py` | Aegis user agent |
| `models/module.py` | Works across providers. Image model, effort and more `/model` commands |
| `scheduler/module.py` | Runs each job in its own chat's channel, catches up missed jobs, blocks scheduler tools inside jobs |
| `shell/module.py` | Strict confirmation, stops the process on cancel, build files bundled |
| `skills/module.py` | Shared skills folder, safer file creation |
| `subagents/module.py` | Job handling rewritten. You can message a finished job |
| `ui/module.py` | Checks questions and forms before showing them |
| `updater/module.py` | Uses `manager.run_update_script()` |
| `web_search/engines.py` | **New.** The one place that asks search engines, also for deep research in `user_modules/research`. Takes turns between free engines and rests one for 10 minutes when it refuses, because they block an address that asks too often. For text, Exa's free public search and then Wikipedia are the backup |
| `web_search/module.py` | Asks `engines.search()` instead of `DDGS` directly, passes its error on and asks the AI to link its sources. Everything else is upstream's |
| `web_reader/pages.py` | **New.** Reads pages, PDFs, Stack Exchange questions and YouTube captions with `user_modules/research/reader.py`. Checks the Web Reader's settings for the address and every redirect, then cleans the text with `ContentSanitizer` without squashing code and paragraphs |
| `web_reader/module.py` | `read()` hands over to `pages.py` and has `about`, `max_chars` and `links`; `read_multiple()` has `about`. Upstream's own way of reading is untouched below that and only runs when Research's files or packages are missing |
| `stable_diffusion/image_tools.py` | **New.** Editing tools and generation through the selected provider |
| `stable_diffusion/module.py` | Approval, model picker, thumbnails, batch delete and zip |
| `stable_diffusion/webui/assets/css/sd_gallery.css` | Gallery selection |
| `stable_diffusion/webui/assets/js/sd_images.js` | Model picker, selection, batch actions |
| `stable_diffusion/webui/templates/modals/sd_gallery_image.html` | Hides favourite and edit on images from the old `image_tools` module |
| `stable_diffusion/webui/templates/modals/sd_gallery_wall.html` | Selection and thumbnails |
| `stable_diffusion/webui/templates/sidebars/gallery.html` | Model picker and selection |

## 7. user_modules

Upstream never touches this folder, so it won't conflict. It can still break when upstream changes something the modules use.

| Module | What it does | What it needs from the app |
|---|---|---|
| `analyst` | Runs Python for the AI in a sandbox. Each chat keeps one locked process (`sandbox.py`: Landlock, seccomp and an audit hook), so variables last between runs until it is idle for 10 minutes. The runner reads the results itself and never follows a link or a path the sandbox names. The AI gets a small copy of its charts. Old runs go only when their storage is full, because chats keep showing their charts. When Python saves a chart, `chart_marks.py` notes where each value sits in the picture, and `analyst_charts_v1.js` shows it under the mouse or finger. Your own edit of a run goes in a separate process that first repeats the chat's earlier runs; only the newest edit is kept. The Stop button for the AI's run floats above the message box, so the chat never moves | `@core.module.tool(bypass_timeout=True)`, the `chat` argument of tools, `_images` tool results (left out when `Chat.set_ephemeral_tool_images` is missing), `message_timestamp.html` slot, `x-image-tool-file` with its address in `IMAGE_TOOL_VIEW_PATHS` (brings its own when `isImageToolView` is missing), a turn's `final_messages` (a plot already in the reply is not shown twice), `above_input_bar` slot, `--floating-input-height` and `chatToolNames` of the `stream` store (no Stop button without it) |
| `artifacts` | HTML, SVG, diagrams. Draws Mermaid in chat. The side panel shows a page's errors with a **Fix with AI** button, keeps older versions to restore, and can be resized or fill the screen | `message_timestamp.html` and `below_page` slots, `htmlPreview` store, `#main-wrapper`, `#user-input` and `showSidebar` in the `ui` store |
| `documents` | The library for files, reports and artifacts, with search, also in scans. Pages have selectable words, links and marked results. Four jobs run side by side, all PyMuPDF work goes through `formats.open_pdf()` (one at a time, PyMuPDF isn't thread-safe). It has its own two-finger zoom, because `base/responsive.css` turns the browser's off. AI answers link to the passage: tool results carry `cite` in the WebUI, a `marked` extension draws `[page 12](#documents/1a2b3c4d/p12 'exact words')` as a small link, and the `passages` route checks each quote against the file. A folder is only a name in the `folder` column, so it is gone when its last file leaves. `formulas.py` works out Excel formulas for workbooks saved without results. The server has LibreOffice and Tesseract with `eng` and `chi_sim` installed for it, and it works without them too | Sidebar, `message_timestamp.html` and user message slots, `_images` tool results (`documents_view` is off when `Chat.set_ephemeral_tool_images` is missing). Analyst and Research save their files through its `library` |
| `extra_themes` | Seven small themes with the animated backgrounds (`theme_effects_*`), and the Claude Desktop theme (`custom-claude.*`, `claude_*.js` and its templates; was its own module `claude_theme` until 2026-12-23): neutral dark greys measured from the Claude Desktop app (page `#181818`, sidebar `#1f1f1f`, message box `#303030`, selected `#404040`), cream light mode, own fonts that switch on with the theme (serif replies, sans for the rest), circling clay dots (a different move for reading, thinking, tools, writing and waiting) with changing words, prompt progress and time while the AI works (instead of core's dots and prompt bar), ring spinners, a plus, an arrow and a clock drawn over core's upload, send, gear and thought icons, hairline edges, styled login page. What moves during a whole reply uses only `transform` and `opacity`, so it costs next to nothing. Selected items are grey; clay is only for actions, links and progress. Its CSS also restyles our Pi, Monitoring and Documents pages. The Aegis theme (`custom-aegis.*`, `aegis_shapes_*.js` with the drawings, `aegis_theme_*.js` that puts them on the page once the styles are there, `aegis_wall_*.webp`, `aegis_smoke_*.webp`) is built on it: its CSS starts by importing `custom-claude.css` and only holds what differs, and `claude_theme_*.js` and `claude_working_*.js` serve both. Stone walls, gold lines, axes instead of dots, a helmet, shield or axes on the start and login pages, cracks that differ per chat, and its own drawing on every empty page. A burning pillar with a climbing garland stands at the edge of the sidebar (one on each side of our login page), soldiers march along the message box of an empty chat, and smoke, embers and a light in the cracks move behind every chat, more of it while a reply is written. What never stops uses only `transform` and `opacity` with fixed values, not under a `filter`: anything else makes the page work for every frame | Copies into `user_webui_themes/`. The backgrounds need the `theme-changed` event and `themeCache` in the `theme` store (each theme's `effects`). Aegis also needs `.welcome-panel` with `.welcome-icon`, `#chat-window`, `.sidebar-shell`, the `title` of each `.sidebar-tab` (its icons go by them), `.cal-empty`, `.mem-empty`, `.sched-empty`, `.login-logo`, and `selectedChat` and `turnHistory` in the `chat` store. The Claude theme also needs: `select[name="font-family"]`, Google Fonts CSP, `top` slot of the login page, `below_chat_history` slot, core's `spin` keyframes, stream states, `isStreamingChat()` and prompt progress in the `stream` store. It overrides core styles by selector, so look at these after a merge: the floating header, the phone's `mobile-header`, `--frost-filter` and `--frost-drop` (`chat/frosted.css`), the area behind `#input:not(.docked)`, `.typing-indicator`, `.pp-prompt`, `.streaming-bubble` (its three `<i>`), `.agent-chain-header`, `.reasoning-wrapper > .header .icon`, `.thinking-label`, `.reasoning-row`, `#upload` and `#send` (their `svg`), `.new-pill`, `.model-tune-btn`, `.thinking-toggle`, `#context-pill`, `.modal .toggle`, `.modal .close`, `.login-card`, `.message.assistant > .segment .content` and the same text while it is written, `.live-turn-shell > .live-answer .content`, `.sidebar-tab`, `#sidebar:not(.collapsed)`, `.time-tabs`, `.autocomplete-dropdown`, `.upload-queue`, `.message-queue`, `.settings-modal .nav`, `.mem-tab`, and the solid pop-ups that use core's `--src-bg-*`. It links `/icon-192.png?v=2`: raise the number there too when that icon changes |
| `humanizer` | Rewrites AI-sounding text with any chat model (`API.send_stream()`), streams it to its page and lists the numbers and links that changed. Until 2026-12-26 it was made for text completion with `jialinyyzz/humanizer` | `API.send_stream()`, `find_provider_for_model()` if there is one, sidebar tab bar |
| `llama_swap` | `/unload` for llama-swap | `get_providers()` and `find_provider_for_model()`, or else `api.url` |
| `monitoring` | Speed and hardware page (`templates/index.html`), reads llama-swap logs, tells `phone_alerts` when a GPU is too hot. The collector's token is a setting, or the variable `OPENLUMARA_MONITOR_TOKEN` | `find_provider_for_model()` or else `api.url`, `self.channel`, `timings` tokens, `#tok-rate`, `#main-wrapper`, sidebar tab bar. The collector's service file has no addresses of its own any more: installing it needs `network.conf`, see its README |
| `phone_alerts` | Alerts on phones and PCs for replies, reminders, scheduled jobs, Pi runs, reports and GPU heat. `pi_coder`, `research` and `monitoring` call its `send_alert()` if it is on. Its key and devices are in `data/phone_alerts.json` | `websocket_manager.broadcast()` with the events `stream_status`, `push`, `ask`, `confirm` and `wizard`, `stream_tasks` (has only messages the user sent), `active_connections`, global `handleWebSocketMessage()`, `chat.load()`, `loadChat()`, `notifications` store, public `/ext-assets/`, `settings_page` and settings sidebar `buttons` slots, `.toggle` |
| `pi_coder` | Pi coding agent, with extensions. `runner.py` starts and stops runs, `pi_run.py` reads what one run did, `pi_model.py` hands Pi our provider and effort, `projects.py` has the folders and what the file explorer does. `undo.py` keeps a copy of a project's files from before each run that changed something (`data/pi_coder/undo`, up to 300 MB), so a run can be undone and redone. `task_queue.py` keeps the tasks sent while Pi was busy (`data/pi_coder/queue.json`) and pauses them after a stop, a failure or a restart | `MODEL_OPTION_DEFAULTS`, `get_model_option()` and `find_provider_for_model()` (each optional), a `chat` parameter filled in for tools and commands, `_images` tool results, `#main-wrapper`, sidebar tab bar |
| `puppets` | Five small voxel puppets for the message box, in every theme: Clawd, Mochi the cat, Bolt the robot, Ember the dragon and Ajax the hero. They follow what the AI does, roam, talk in bubbles, nap now and then, can be petted, dragged and dressed up, and each has moves of its own. Its settings show a live preview to flip through them (`daily` takes turns); saving swaps the puppet without a reload. Or type "hey bolt". `stay()` in the engine catches a puppet's own errors, see the note on `Alpine.effect` below. Browser only, no AI. More can be added, see its README | `#chat-window #input .input-wrapper` (positioned, does not clip), `head` slot with `module_config`, `settings_page` slot, `.module-drilldown .section-desc` (the preview moves itself under it), `activeModule` and `updateSetting()` of the settings window, `categories` and `originalCategories` in the `settings` store (replaced on every save, which is how it notices one), stream states, `isStreamingChat()`, `streamingChatIds`, `chatTitles`, `pendingAsk`, `pendingConfirm`, `loadChat()`, `forceScrollToBottom()`, `chat-deleted` event. It stands on or hangs from `#sidebar .sidebar-tab`, `#tok-rate`, `.monitor-chip`, `.back-btn`, `.chat-menu-btn`, `.message.user`, `.welcome-icon`, `#scroll-to-bottom` and `#chat-list .item.active`, and skips what is missing |
| `research` | Deep research and the sources under each answer that used the web. It has no search or page tool of its own: the AI uses `web_search` and `web_reader`. `reader.search_web()` uses the `engines.py` of `web_search`, and `web_reader` reads pages with `reader.read_page()`. Deep research runs in the background. `deep.py` plans, searches and takes numbered notes from every page, looks for gaps, then writes the report from all notes. In the WebUI the chat card shows the plan first, to change or start it; it starts by itself after `plan_review_seconds`. `llm.py` keeps the model it started with, uses its thinking settings only for the report and continues a report that was cut off. `cite.py` drops links the model made up and lists only the sources it cites. `reader.py` reads pages, PDFs, Stack Exchange questions and YouTube captions; it never opens private addresses, unless the Web Reader's settings allow it. `reports.py` stores the reports. The setting `time_limit_minutes` replaced `max_time_sec` | `find_provider_for_model()` and `get_max_context()`, or else `api.url`, `api.max_context` and the app's one model, `_ssl_ctx` of the API, `message_timestamp.html` slot, `modules/web_search/engines.py` (a plain `DDGS` search when it is missing), the tool results of `web_search` and `web_reader` |

All of them also use:

- `channels.webui.api` routes, including routes that return a raw `Response` (see below)
- `simpleApiFetch`, `simpleApiPost`, `toolResponse` and `toolDisplayName` in the browser
- The `ui`, `chat` and `stream` stores

When you change a released JS or CSS file in a user module, rename it (`_v7` to `_v8`) so the CDN doesn't serve the old one.

Two traps in the browser:

- **Module scripts load before the app's stores**, sometimes before Alpine. Use `Alpine.store("ui")?.` in anything that runs at load, and add listeners such as `hashchange` after `alpine:initialized`.
- **An error inside `Alpine.effect` freezes the page:** nothing updates any more until a reload.

### On the original OpenLumara

All 11 modules also run on unmodified upstream (tested on `755e74c0`, 2026-12-25). Keep it that way: check with `hasattr` or `getattr` before using something only this fork has, and don't put our name or addresses in a module.

- **Files and pictures:** upstream wraps every module answer in JSON. The modules that send files make `api_result()` in `channels/webui/utils.py` pass a `Response` through. Here `server.py` already does that before calling it, so the same lines change nothing.
- **One model:** upstream has `api.url`, `api.key` and `model.name` instead of providers.
- **Not there:** `documents_view`, Pi's screenshots and Analyst's charts for the AI (upstream can't hand pictures from a tool to the model), Google Fonts in the Claude and Aegis themes (its CSP blocks them, so they use system fonts), themes on the login page (it blocks module scripts before you sign in, which shows as harmless script errors), and **Stop** for a tool that is already running.

To test: unpack `git archive upstream/dev` in an empty folder, add `user_modules/`, give it a venv and a config of its own, and open every module once.

## 8. Known gaps

None right now. List anything here that upstream has and we lost or broke, with how to fix it.

## 9. Keeping this file current

Update it in the same commit when you:

- Edit an upstream file for the first time: add a row in section 6.
- Undo an edit, or upstream adopts it: remove the row.
- Replace or remove something of upstream's: add a row in section 2.
- Finish a merge: update the date, commits and counts at the top, and section 3 if a new file conflicted.

This lists the files that section 6 should cover:

```
git diff --name-status upstream/dev dev -- . ":!user_modules"
```

It will also list this file.
