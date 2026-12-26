# How to set up Aegis

This guide takes you from nothing to a finished setup, with every module configured. It is written so
that an AI assistant can follow it for you, and it works just as well if you do it yourself.

## Let your AI do it

Send this to an AI that can run commands on the computer Aegis should run on, such as Claude Code or
Codex. A normal chat AI works too: it tells you what to type, and you tell it what happened.

```text
Set up Aegis on this computer with me. Read this whole guide first and follow it:
https://github.com/Godl1nk/openlumara/blob/dev/HOW_TO_SETUP.md
Ask me the questions in step 1, then do one step at a time and check that each one works.
```

## Rules for the AI

1. **Read the whole guide before you start.** Then ask the questions in step 1.
2. **Never ask for passwords, API keys or tokens in the chat.** The person types them into Aegis's own
   settings page. Don't print `config.yml` or a token either, because `config.yml` holds the keys.
3. **Ask before you** install programs, use `sudo`, open a firewall port or put Aegis on the internet.
4. **Edit `config.yml` only while Aegis is stopped**, and copy it first. A running Aegis writes its own
   version over yours.
5. **Check each step** with the test written there before you go on. If one fails, look at
   [Problems and fixes](#problems-and-fixes).
6. **Turn on what the person wants, not everything.** Every tool takes up room in the model's memory,
   see [step 4](#4-choose-the-modules).
7. **At the end, say what you set up**, what you left out, and what only the person can do.

The app is called Aegis. Its folder, its files and some names in the code still say `openlumara`, after
the project it is based on. Leave those names alone.

## Contents

1. [Questions to ask first](#1-questions-to-ask-first)
2. [Install and start](#2-install-and-start)
3. [Connect a model](#3-connect-a-model)
4. [Choose the modules](#4-choose-the-modules)
5. [Set up our modules](#5-set-up-our-modules)
6. [Set up the built-in modules](#6-set-up-the-built-in-modules)
7. [Use it on a phone and other devices](#7-use-it-on-a-phone-and-other-devices)
8. [Start it with the computer](#8-start-it-with-the-computer)
9. [Telegram, Discord and other apps](#9-telegram-discord-and-other-apps)
10. [Final check](#10-final-check)
11. [Update, back up, move, remove](#11-update-back-up-move-remove)

Then: [Problems and fixes](#problems-and-fixes)

---

## 1. Questions to ask first

| Ask | Why |
|---|---|
| Which computer should Aegis run on: Windows, macOS or Linux? Is it on all the time? | It has to be on whenever someone wants to use it |
| Where does the model run: on this computer, on another one, or with a paid service? | [Step 3](#3-connect-a-model) |
| What is the model called, and how much context does it have? | Decides how many modules fit |
| What do you want to do: documents, charts, research, coding, pictures? | [Step 4](#4-choose-the-modules) |
| Do you want it on your phone, at home only or everywhere? | [Step 7](#7-use-it-on-a-phone-and-other-devices) |
| Should it start with the computer? | [Step 8](#8-start-it-with-the-computer) |

## 2. Install and start

### What it needs

| | |
|---|---|
| Always | Git, and [uv](https://docs.astral.sh/uv/getting-started/installation/) **or** Python 3.12 or newer |
| Space | About 150 MB, or 800 MB with every module |
| Memory | About 250 MB for Aegis. The model needs its own |

uv is the easy way: it is quick and brings the right Python along if yours is too old.

```bash
# Windows (PowerShell). Open a new window afterwards
winget install --id Git.Git -e
winget install --id astral-sh.uv -e

# macOS
brew install git uv

# Debian, Ubuntu
sudo apt install git curl
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Without uv on Debian or Ubuntu: `sudo apt install git python3 python3-venv`, if `python3 --version`
shows 3.12 or newer.

### Download and start

```bash
git clone https://github.com/Godl1nk/openlumara
cd openlumara
./run.sh          # Windows: .\run.bat
```

Use `git clone`. The file `curl.sh` in the repository installs the original OpenLumara instead.

The first start takes about a minute, because it installs what it needs into `.venv/` in this folder.
It is ready when it says `Starting WebUI on http://127.0.0.1:3000`. `failed to load module artifacts`
during the very first start is normal: it loads a moment later.

**An AI that needs its terminal back** can start it in the background and read the log:

```bash
nohup ./run.sh > aegis.log 2>&1 < /dev/null &
```

```powershell
Start-Process cmd -ArgumentList '/c .\run.bat > aegis.log 2>&1' -WindowStyle Hidden
```

**Check:** open <http://127.0.0.1:3000>. Use this address, not `localhost`: Aegis refuses live
connections from `localhost` unless you [allow it](#problems-and-fixes).

**No screen on that computer?** Open it from another one through SSH, with the same port on both sides:
`ssh -L 3000:127.0.0.1:3000 user@server`, then go to <http://127.0.0.1:3000> there.

**Stop it** with Ctrl+C in its window. In the background: `kill` its process on Linux and macOS, or end
it in the Task Manager on Windows. Do that while no reply is being written.

### Where things are

| Path | What it holds |
|---|---|
| `config.yml` | Every setting, passwords and keys included. Made at the first start |
| `data/` | Chats, documents, memories and everything else Aegis saves |
| `data_backups/` | A zip of `data/` every 7 days |
| `skills/`, `sandbox/`, `user_channels/`, `user_webui_themes/` | Your own additions |

Git ignores all of these, so an update never touches them.

## 3. Connect a model

Aegis talks to any server with an OpenAI-compatible API. It needs the base address, which nearly always
ends in `/v1`.

| Server | Base address | What to watch |
|---|---|---|
| llama.cpp | `http://HOST:8080/v1` | Start it with `--jinja`, or tools don't work, and with a big enough context: `-c 65536` |
| llama-swap | `http://HOST:8080/v1` | The same options, in each model's `cmd` |
| Ollama | `http://HOST:11434/v1` | Its context is small by default. Set `OLLAMA_CONTEXT_LENGTH=65536` for the Ollama server |
| vLLM | `http://HOST:8000/v1` | Needs `--enable-auto-tool-choice` and the `--tool-call-parser` of your model |
| OpenAI | `https://api.openai.com/v1` | API key |
| OpenRouter | `https://openrouter.ai/api/v1` | API key. One key for models of many companies |
| DeepSeek, Groq, Mistral, Together | Listed on the page | API key |

`HOST` is `127.0.0.1` when the model runs on the same computer. Otherwise it is that computer's
address, and its server must listen on the network (`--host 0.0.0.0`, or `OLLAMA_HOST=0.0.0.0`).

**The model must support tool calling.** Without it chat works, but the modules can't do anything.

### Add it

The person does this, so the key never passes through a chat:

1. Open the settings (gear icon) → **Api**.
2. Pick the service, or **Custom URL** and type the address. Type the API key if there is one.
3. Press **Test**. It shows how many models it found. Then press **Add**.
   If a server has no model list, or leaves a model out, type the model's exact name in the box under its
   models and press **Add model**.
4. In the list, choose the model as **Default chat**.
5. Open that model's options and set **Context** to what the server really gives it. This matters:
   Aegis guesses it from the name, or takes 32,768. If the number is too high, long chats fail.
   If it is too low, chats are summarized too early.

These changes count at once, without saving.

**For the AI:** a server without a key can also be added from the terminal, while Aegis runs. This only
works on the same computer, and once a login is set it only works in the browser. On Windows, run it in
Git Bash.

```bash
A=http://127.0.0.1:3000/api; H='X-OpenLumara: 1'; J='Content-Type: application/json'
curl -s -X POST -H "$H" -H "$J" $A/provider/test -d '{"url":"http://127.0.0.1:8080/v1"}'
curl -s -X POST -H "$H" -H "$J" $A/provider/add  -d '{"name":"Local","url":"http://127.0.0.1:8080/v1","key":""}'
# use the "id" from that answer, and a model from its list
curl -s -X POST -H "$H" -H "$J" $A/model/set -d '{"name":"MODEL","provider_id":"p_xxxxxxxx"}'
curl -s -X POST -H "$H" -H "$J" $A/provider/model/update \
  -d '{"provider_id":"p_xxxxxxxx","model_id":"MODEL","settings":{"context_length":"65536"}}'
```

**Check:** send "hello" in a chat and wait for the answer. Then ask "Remember that my favourite colour is
green". If the model can use tools, the chat shows a memory step above the answer.

### Settings worth knowing

| Where | Setting | Default | What it does |
|---|---|---|---|
| Api, per model | Thinking | Default | How long the model thinks before it answers |
| Api, per model | Advanced | | Longest answer, number of messages sent, extra request fields, whether it is a picture model |
| Model | Context Compression Threshold | 0.7 | How full the context may get before the chat is summarized |
| Model | Dynamic Tool Loading | off | Sends only a few tools at first. Helps models with little context |
| Core | Tool Timeout | 30 | Seconds a tool may take. Analyst, Pi and research have their own limits |
| Core | Enable Concurrency | off | More than one reply at a time. Only for servers that can do that |

## 4. Choose the modules

**Modules** are the built-in ones. **Your Modules** are ours, and they are all off at first.

### How many fit

Each module adds tools that the model has to read with every new chat. With everything on, that is
about 120 tools and 15,000 tokens before the first word.

| Context of the model | Suggestion |
|---|---|
| Under 32,000 | Two or three modules, and turn on **Dynamic Tool Loading** |
| 32,000 to 64,000 | The basic set below, and what the person really needs |
| Over 64,000 | Whatever they like |

### What to pick

| The person wants | Turn on under Your Modules | Turn on under Modules |
|---|---|---|
| Answers from the web, with sources | `research` | `web_search`, `web_reader` |
| Reports on a topic | `research` | `web_search`, `web_reader` |
| Work with PDF, Word, Excel, PowerPoint | `documents` | |
| Charts, statistics, calculations | `analyst`, `documents` | `calculator` |
| Small apps, pages, drawings, diagrams | `artifacts` | |
| Coding projects | `pi_coder` | |
| Speed and hardware numbers | `monitoring` | |
| A nicer look | `extra_themes`, `puppets` | `writing_style` |
| Alerts on the phone | `phone_alerts` | |
| Pictures | | `stable_diffusion` |
| Notes, lists, questions with buttons | | `notes`, `lists`, `ui` |
| Tools from MCP servers | | `mcp` |

A good basic set is `web_search`, `web_reader`, `calculator`, `notes`, `lists`, `ui`, `updater`,
`documents`, `artifacts`, `analyst`, `research`, `extra_themes` and `puppets`.

### Turn them on

**In the app:** settings → **Modules** or **Your Modules** → switch them on → **Save**. Aegis restarts
itself and installs what they need. The first time takes about a minute.

**In the file**, for an AI: stop Aegis, copy `config.yml`, then move the names from `disabled` to
`enabled`.

```yaml
modules:
  enabled:
  - web_search
  - web_reader
  # leave the names that are already here
  disabled:
  - shell
  # leave the rest here
user_modules:
  enabled:
  - analyst
  - artifacts
  - documents
  - extra_themes
  - puppets
  - research
  disabled:
  - humanizer
  - llama_swap
  - monitoring
  - phone_alerts
  - pi_coder
```

- Change only these lines and keep everything else in the file.
- **An empty list must be written as `[]`**, for example `disabled: []`. With nothing after the colon,
  Aegis doesn't start.
- To turn off a module or channel that is on by default, put it in `disabled`. If you only delete its
  name, it comes back.
- The settings of a module are in the same file, under `modules: settings: NAME:` or
  `user_modules: settings: NAME:`. They appear after the module has been on once.

**Check:** the log says `loaded user module : NAME` for each one, and no `failed to load module`.

## 5. Set up our modules

All settings below are in settings → **Your Modules** → the module. Where it says "nothing", turning it
on is enough. The Python packages install themselves. Most also have **Enable Webui Extension**: leave it on,
or their page and buttons are gone.

### Analyst

Runs Python for charts, statistics and calculations, locked away from your files and the network.

**Also needs:** nothing. Charts with Chinese, Japanese or Korean text need a font for it on Linux:
`sudo apt install fonts-noto-cjk`.

| Setting | Default | What it does |
|---|---|---|
| Timeout Seconds | 15 | Longest time for one run (3 to 600) |
| Max Memory Mb | 1024 | Memory for one run (256 to 4096) |
| Keep Minutes | 10 | How long a chat's Python stays open, so the next run still has its variables. 0 starts fresh each time |
| Storage Mb | 2048 | Space for charts and files of old runs |
| Show Ai Charts | on | The AI looks at its own charts to fix them. Turn it off if the model can't see pictures |

**Check:** ask "Draw a bar chart of 3, 5 and 2 with Python".

### Artifacts

Web pages, small apps, drawings and diagrams that open beside the chat.

**Also needs:** nothing. **Setting:** Max Size Kb (512), the biggest size of one artifact.

**Check:** ask "Make a small stopwatch as an artifact".

### Documents

The library for files, reports and artifacts, with search inside every file.

**Also needs:** nothing for PDF, text and pictures. Two programs add more:

| Program | What it adds | Windows | macOS | Debian, Ubuntu |
|---|---|---|---|---|
| LibreOffice | Page views of Word, Excel and PowerPoint files, and older Office formats | `winget install --id TheDocumentFoundation.LibreOffice -e` | `brew install --cask libreoffice` | `sudo apt install libreoffice` |
| Tesseract | Search in scanned pages and photos | `winget install --id tesseract-ocr.tesseract -e` | `brew install tesseract` | `sudo apt install tesseract-ocr` |

- **Windows:** add `C:\Program Files\LibreOffice\program` and `C:\Program Files\Tesseract-OCR` to the
  PATH, open a new window and start Aegis again.
- **Other languages for scans:** install only the ones you need, for example
  `tesseract-ocr-chi-sim` or `tesseract-ocr-deu`. Aegis uses English and the first two others by name.
- Restart Aegis after you install either program.

| Setting | Default | What it does |
|---|---|---|
| Max File Size Mb | 32 | Biggest file you can add (1 to 256) |
| Read Scanned Pages | on | Reads scans in the background, if Tesseract is there |

**Check:** `soffice --version` and `tesseract --list-langs` work in a new terminal. Then open **Documents**
in the sidebar, add a file and search for a word in it.

### Research

Writes reports from many web pages, with sources, and lists the sources under normal answers.

**Also needs:** `web_search` and `web_reader` under **Modules**, so normal answers can use the web too.
No key and no account.

| Setting | Default | What it does |
|---|---|---|
| Max Rounds | 4 | Most rounds of searching and reading |
| Time Limit Minutes | 20 | Then it stops reading and writes. A quick research takes half of it, a deep one twice as much |
| Plan Review Seconds | 20 | How long you can change the plan before it starts. 0 starts at once |
| Extraction Concurrency | 2 | Pages the model reads at the same time. Use 1 or 2 with one graphics card |
| Searxng Url | empty | Your own [SearXNG](https://docs.searxng.org/) server. It must allow JSON: add `json` under `search: formats:` in its `settings.yml` |

**Check:** ask "What is the newest Python version? Search the web." The answer has a **Sources** button.

### Pi Coder

The [Pi](https://pi.dev) coding agent: it writes projects, runs commands and shows what it made.

> **Good to know:** Pi works with all the rights of the user that runs Aegis. It is not locked in like
> Analyst. On a shared or public server, run Aegis as a user of its own, or turn **Allow Bash** off.

**Also needs:** [Node.js](https://nodejs.org/en/download) 22.19 or newer. The one from `apt` is often too
old, so check `node --version`. Then:

```bash
npm install -g @earendil-works/pi-coding-agent
```

Git is needed for some extensions. Pi can also look at the pages it builds, if you add a browser:
`npm install -g agent-browser`, then `agent-browser install` (on Linux `agent-browser install --with-deps`).

Pi uses the model you chose in Aegis. You don't need to sign in to Pi or give it a key.

| Setting | Default | What it does |
|---|---|---|
| Workspace Root | empty | Folder for its projects. Empty means `data/pi_workspaces` |
| Allowed Paths | empty | Other folders Pi may open, one per line |
| Allow Bash | on | Whether Pi may run commands |
| Enable Vision | on | Pi may look at pictures. Turn it off if the model can't |
| Pi Binary | empty | Path to `pi`, if Aegis doesn't find it |
| Provider Override, Model Override | empty | Use another model than the chat does, through Pi's own sign-in |
| Thinking Level | auto | Auto follows the model's setting in Aegis |
| Timeout Seconds | 1800 | Longest run. 0 means no limit |
| Max Concurrent Runs | 2 | Runs at the same time (1 to 6) |

**Extensions** are easier to add on the Pi page itself, under **Extensions**. Their code runs with the
same rights as Pi, so only add ones you trust.

**Check:** open **Pi** in the sidebar, create a project and send "Make a page that says hello".

### Monitoring

Speed, context, cache and hardware of the machine that runs the model.

**Also needs:** nothing for speeds. They work at once, also with llama-swap. Hardware numbers need the
small collector `user_modules/monitoring/hardware.py` on the machine that runs the model. On Linux it
only needs Python 3. Elsewhere, install `psutil` as well.

1. **Make a token** of at least 24 characters on the model's machine and start the collector with it:

   ```bash
   OPENLUMARA_MONITOR_TOKEN=$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')
   export OPENLUMARA_MONITOR_TOKEN
   python3 hardware.py
   ```

2. **Connect it** to Aegis:

   | Where the model runs | Start the collector with | Collector Url |
   |---|---|---|
   | Same computer as Aegis | Nothing more | `http://127.0.0.1:8765/stats` |
   | Another computer, over SSH | Nothing more. On Aegis's computer, keep `ssh -NT -L 8765:127.0.0.1:8765 user@model-pc` running | `http://127.0.0.1:8765/stats` |
   | Another computer, over WireGuard | `--bind MODEL_PC_IP --allow-peer AEGIS_IP`, both WireGuard addresses | `http://MODEL_PC_IP:8765/stats`, and turn on **Collector Wireguard** |

3. **Type the token** into **Collector Token**. The person does this: `echo "$OPENLUMARA_MONITOR_TOKEN"` shows it
   in the terminal from step 1.

The [module's README](user_modules/monitoring/README.md#ubuntu-service) shows how to install the
collector as a service, so it starts with the machine.

| Setting | Default | What it does |
|---|---|---|
| Collector Url, Collector Token | empty | See above |
| Collector Wireguard | off | Allows plain HTTP to a private address. Only for a WireGuard connection |
| Llama Swap Logs | on | Reads live speeds and the loaded model from llama-swap |
| Gpu Warm, Gpu Hot | 75, 85 | Temperatures in °C for a warning and an alert |

**Check:** send a message, then open **Monitoring** in the sidebar. It shows the speed of that reply.

### Phone Alerts

Tells you when a reply, report, reminder or Pi run is ready, even with the app closed.

**Also needs:** Aegis on an **HTTPS** address, see [step 7](#7-use-it-on-a-phone-and-other-devices).
Phones don't allow alerts without it. No account: it makes its own keys.

It has no settings here. Each device turns it on for itself:

1. **iPhone or iPad:** open Aegis in Safari → **Share** → **Add to Home Screen**, then open it from there.
   Android and computers can skip this.
2. Settings → **Phone Alerts** → **Turn on alerts**, and allow them.
3. Press **Send a test**, and choose what to be told about.

### Extra Themes

Nine themes, among them Aegis and Claude. **Also needs:** nothing.

Pick one in settings → **Appearance**: Aegis, Claude, Abyss, Blueprint, Cyberdeck, Solaris, Hanami, Ink or
Wire. Reload the page if they are missing. Each device keeps its own choice.

### Puppets

A small puppet that lives on the message box. **Also needs:** nothing.

| Setting | Default | What it does |
|---|---|---|
| Puppet | `clawd` | `clawd`, `mochi`, `bolt`, `ember`, `ajax`, `daily` for a different one each day, or `none` |
| Roams | on | Lets it leave the message box |
| Talks | on | Lets it say things in small bubbles. It uses no AI for that |

### Humanizer

Rewrites text that sounds like AI. Type `/humanize` and your text.

**Also needs:** it works with your chat model, but it is made for the model
[jialinyyzz/humanizer](https://huggingface.co/jialinyyzz/humanizer). Run that on your model server and add
it under **Api** first.

| Setting | Default | What it does |
|---|---|---|
| Model | empty | The model to use. Empty means the chat model |
| Api Style | `openai` | How its server takes plain text: `openai` (llama-swap, vLLM), `llama_cpp` or `ollama` |
| Base Url, Api Key | empty | Only for a server that isn't listed under **Api** |
| Request Timeout | 900 | Seconds to wait |
| Max Input Chars, Max Output Tokens | 20000, 2048 | Longest text in and out |

Leave the others (temperature, top p and k, penalties, prompts) as they are. They match the model's own instructions.

### Llama Swap

Adds `/unload` (or `/ul`) to free the graphics card. Only useful with a
[llama-swap](https://github.com/mostlygeek/llama-swap) server.

**Also needs:** nothing, if llama-swap is listed under **Api**: address and key come from there.
Otherwise fill in Router Url and Api Key. Timeout Seconds (30) is how long it waits.

**Check:** type `/unload` while no reply is running.

## 6. Set up the built-in modules

They are in settings → **Modules**. These are on from the start: `auto_backup`, `calendar`, `chats`,
`docs`, `identity`, `memory`, `models`, `modules`, `scheduler`, `time` and `tutorial`. You can turn
`tutorial` off once you know your way around.

| Module | What it does | What to set up |
|---|---|---|
| `web_search` | Searches the web, without a key | Max Results (5). Optional: a proxy, allowed or blocked sites |
| `web_reader` | Reads web pages and PDFs | Nothing |
| `http` | Raw web requests, for APIs | Allowed ports and sites. Your local network is blocked at first |
| `mcp` | Tools from MCP servers | Http: addresses like `http://localhost:8000/mcp`. Stdio: commands like `uvx mcp-server-time`. SSE: older servers |
| `stable_diffusion` | Makes and edits pictures, with a gallery | See below |
| `shell` | Runs commands in a locked container | Linux or macOS with Podman or Docker. See below |
| `coder` | Edits code in folders you allow | Sandbox Paths: the folders. Pi Coder is the stronger choice for whole projects |
| `skills` | Uses skill files | Put them in `skills/`, or install them under **Your Skills** |
| `subagents` | Hands small jobs to helpers | Run In Background only if your server can answer two requests at once |
| `scheduler`, `calendar` | Jobs and reminders | Notification Channel: where to tell you (`webui`, `telegram`, …) |
| `memory` | Remembers things about you | Insert Nudge Prompt, if the AI forgets to use it |
| `identity` | The AI's character and your standing wishes | Identity: write it here. Allow Ai To Change Identity |
| `time` | Tells the AI the time | Timezone, if it isn't the computer's |
| `writing_style` | Tone, length, emoji, lists | Pick from the lists |
| `characters` | Role play | Your Name, Your Profile |
| `notes`, `lists`, `calculator`, `ui` | Notes, lists, exact sums, questions with buttons | Nothing |
| `docs` | Lets the AI read text files | Folders: `docs` at first, which holds the app's own guide |
| `auto_backup` | Zips `data/` | Every 7 days into `data_backups`. Backup Retention Count: 0 keeps all, 4 keeps the last four |
| `updater` | Adds `/update` | Nothing |
| `replacer`, `token_threshold` | Replaces words, warns when a chat is nearly full | The words, the threshold |
| `file_manager`, `host_shell` | **Full access to your computer** | Hidden until **Show Unsafe Settings** is on (`show_unsafe_settings` of the `webui` channel in `config.yml`). Leave them off unless the person asks for them and knows the risk |

### Pictures

| What you have | Backend | What else to set |
|---|---|---|
| stable-diffusion.cpp or KoboldCpp | `sdcpp` | URL, for example `127.0.0.1:8080` |
| Automatic1111 | `a1111` | URL |
| Lemonade or another OpenAI-style picture server | `openai` | URL and Model |
| A service you added under **Api** | `selected_provider` | Under **Api**, mark the model as a picture model and choose it as **Default gen** |

Pictures are saved in `gen_images` in your home folder (Output Folder). Steps, Cfg Scale and Resolution
depend on the model. Ask Before Generate makes the AI ask first.

### Shell

1. Install [Podman](https://podman.io/docs/installation) or Docker. With Docker, the user that runs Aegis
   must be allowed to use it (`docker ps` works without `sudo`).
2. Turn on `shell` and restart. The first start builds its container, which can take some minutes.
3. Optional: **Internet Access** (off), Memory Limit, Execution Timeout, and Sandbox Path, the only folder
   it can see. **Enable Confirmation** asks you before each command.

It uses [gVisor](https://gvisor.dev) as an extra lock if `runsc` is installed.

## 7. Use it on a phone and other devices

At first only the computer Aegis runs on can open it. **Set a login before you change that.**

**The login.** The person opens settings → **Channels** → **Webui**, turns on **Require Login**, types a
**Username** and a long **Password**, and saves. The password is theirs, so the AI should not see it.

Then pick one way:

| Way | Good for | HTTPS, for Phone Alerts |
|---|---|---|
| **A. Tailscale** | Yourself, everywhere. Nothing is open to the internet. The easiest | Yes |
| **B. Own domain with Caddy** | A server with a public address | Yes |
| **C. Cloudflare Tunnel** | Own domain, without opening a port at home | Yes |
| **D. Home network only** | Quick, at home | No |

### A. Tailscale

1. Install [Tailscale](https://tailscale.com/download) on the computer and the phone, with the same account.
2. On the computer, run `tailscale serve --bg 3000`. It shows an address like
   `https://my-pc.example.ts.net`, and helps you turn on HTTPS if it is still off.
3. In settings → **Channels** → **Webui**, add `my-pc.example.ts.net` to **Allowed Domains**. Save.

### B. Own domain with Caddy

Point the domain at the server, install [Caddy](https://caddyserver.com/docs/install), and put this in its
`Caddyfile`. It gets the certificate by itself.

```text
aegis.example.com {
    reverse_proxy 127.0.0.1:3000
}
```

Add `aegis.example.com` to **Allowed Domains**. Open only ports 80 and 443 in the firewall, not 3000.

With another proxy, pass on WebSockets, `Host` and `X-Forwarded-Proto`. If it runs on another machine or in
a container, start Aegis with `FORWARDED_ALLOW_IPS` set to the proxy's address.

### C. Cloudflare Tunnel

Create a tunnel in the Cloudflare dashboard, point its public name at `http://127.0.0.1:3000`, and add that
name to **Allowed Domains**.

### D. Home network only

Set **Network Mode** to `internet`. The name is misleading: it means that Aegis listens on every network of
this computer. Aegis refuses to start that way without a login. Open `http://COMPUTER_IP:3000` on the phone,
and allow port 3000 in the firewall for your home network. Don't forward the port in your router.

For A, B and C, **leave Network Mode on `local`**.

**Check:** the page opens on the phone, asks for the login, and a message gets an answer. Then add it to the
Home Screen, and it opens like an app.

| Other settings in **Webui** | Default | What it does |
|---|---|---|
| Port | 3000 | |
| Login Lifetime | 30 | Days until you sign in again |
| Trusted Networks | Private networks | Without a login: who may open Aegis at all |
| Allow External Media | off | Shows pictures from other websites in answers. They can be used to leak data |
| Enable Latex | off | Draws maths formulas |
| Ai Chat Names | on | The model names new chats |
| Message Style | `page` | `chat` shows bubbles |
| Enable Admin Settings | on | Off hides the settings for everyone. Only the file can turn it back on |

The rest only shows or hides parts of the page. For one fixed address of your own, set Network Mode to `custom` and
type it in Custom Host.

## 8. Start it with the computer

Stop the running Aegis first, or the port is taken.

**Linux.** Put this in `/etc/systemd/system/aegis.service`, with your user and folder:

```ini
[Unit]
Description=Aegis
After=network-online.target
Wants=network-online.target

[Service]
User=YOUR_USER
WorkingDirectory=/home/YOUR_USER/openlumara
ExecStart=/home/YOUR_USER/openlumara/run.sh
Restart=on-failure
RestartSec=5
TimeoutStopSec=15

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now aegis
journalctl -u aegis -f        # the log
```

If uv is in `~/.local/bin`, add `Environment=PATH=/home/YOUR_USER/.local/bin:/usr/local/bin:/usr/bin:/bin`
under `[Service]`.

**Windows.** Press Win+R, type `shell:startup`, and put a shortcut to `run.bat` in the folder that opens.
Aegis starts when you sign in.

**macOS.** Make a file `Aegis.command` with the two lines `#!/bin/sh` and `exec "$HOME/openlumara/run.sh"`,
run `chmod +x` on it, and add it in System Settings → General → Login Items.

**Check:** restart the computer and open Aegis.

## 9. Telegram, Discord and other apps

They are in settings → **Channels**. Turn one on, fill it in, save, and let Aegis restart. The person types
the tokens.

| Channel | What to set up |
|---|---|
| `telegram` | Token from [@BotFather](https://t.me/BotFather). Make up a Pairing Code, then send `/start CODE` to the bot |
| `discord_bot` | Token from the [Discord Developer Portal](https://discord.com/developers/applications), with Message Content Intent on. Authorized User Ids: yours. Target Channel Id |
| `matrix` | Homeserver, User Id and Password of an account for the bot. Still experimental |
| `ntfy` | Server and Topic of [ntfy](https://ntfy.sh). Only sends notifications. On the public server, pick a topic nobody can guess |
| `api_bridge` | Lets other programs talk to Aegis at `http://127.0.0.1:8000/v1`. Api Key: make one up |
| `cli`, `cli_lite` | Chat in the terminal. `cli` is on at first. Turn it off for a server that runs in the background |
| `logger` | Writes the log to a file. Path: `lumara.log` |

## 10. Final check

- [ ] A message gets an answer, and the model's **Context** is right
- [ ] The log has no `failed to load module`
- [ ] Each module you turned on passed its check in step 5
- [ ] With a login: a private window asks for it
- [ ] On the phone: the page opens and answers arrive
- [ ] After a restart of the computer, Aegis is back
- [ ] `config.yml` and `data/` are part of the person's backup

Then tell the person what is on, what you left out and why, and how to update.

## 11. Update, back up, move, remove

**Update:** settings → **Updates** → **Update now**. Aegis restarts by itself. Or run `./update.sh`
(Windows: `.\update.bat`) and start Aegis again. Reload open pages afterwards.

**Back up:** `auto_backup` zips `data/` into `data_backups/`, on the same disk. Copy that folder and
`config.yml` to another place now and then.

**Move to another computer:** install Aegis there, stop it on both, then copy `config.yml`, `data/`,
`skills/`, `sandbox/`, `user_channels/` and `user_webui_themes/` over.

**Remove:** remove the service or shortcut, then delete the folder. Pictures are in `gen_images` in your
home folder.

---

## Problems and fixes

| What you see | Why, and what to do |
|---|---|
| The page opens, but nothing loads or answers never arrive | The address isn't allowed. Use `http://127.0.0.1:3000`, or add the name you use to **Allowed Domains**, such as `localhost:3000` or `aegis.example.com` |
| `'NoneType' object is not iterable` at the start | An empty `enabled:` or `disabled:` in `config.yml`. Write `[]` after it |
| `WebUI startup aborted! Setting are insecure` | Network Mode is `internet` without a login. Set the login, or go back to `local` |
| The port is already in use | Another Aegis is still running, or another program has it. Stop it or change **Port** |
| `no python binary found`, or an error about the Python version | Install uv, delete the `.venv` folder and start again |
| `failed to load module mcp: No module named 'pywintypes'` on Windows | Only at the first start with `mcp`. Press **Restart Server** in the settings |
| `No model list at this address` when you press **Test** | Either the address is wrong, often a missing `/v1`, or the server doesn't list its model. Then add it anyway and type the model's name |
| The AI says it can't search, open files or draw charts | The module is off, the model can't use tools, or its server needs an option for that, see [step 3](#3-connect-a-model) |
| Replies stop, or the AI forgets the start of a chat | **Context** is higher than what the server gives. Set both to the same number |
| Every first answer is slow | The model reads all tools first. Turn off modules you don't use |
| No page views for Word, Excel or PowerPoint | LibreOffice isn't found. `soffice --version` must work in a new terminal. Then restart Aegis |
| `Pi CLI ('pi') not found` | Install it, see [Pi Coder](#pi-coder). If it is there, put its path in **Pi Binary** |
| Web pages fail with `SSL verification failed` on Windows | See below |
| Phone Alerts has no **Turn on alerts** button | The address isn't HTTPS, or on an iPhone the app wasn't opened from the Home Screen |
| Monitoring shows no hardware | Wrong address or token. On Aegis's computer, `curl -H "Authorization: Bearer TOKEN" COLLECTOR_URL` must show numbers |
| You locked yourself out | Stop Aegis, set `require_login: false` in `config.yml`, start it and set a new password |

**`SSL verification failed` on Windows.** Python only knows the certificates Windows has already
downloaded, so some sites fail. Give it a full list: save this as `start-aegis.bat` in the Aegis folder and
start Aegis with it.

```bat
@echo off
cd /d "%~dp0"
if not exist .venv\Lib\site-packages\certifi uv pip install --python .venv certifi
set SSL_CERT_FILE=%~dp0.venv\Lib\site-packages\certifi\cacert.pem
call "%~dp0run.bat"
```

**To find any other problem,** start Aegis with `--debug` and read the log, or look at settings →
**System Logs**. `/help` in a chat lists all commands.
