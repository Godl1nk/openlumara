<h1 align="center">
  <img src="channels/webui/pwa/icon.svg" alt="" width="96"><br>
  Aegis
</h1>

<p align="center">Your own AI workspace: chat, documents, research, charts and coding,<br>running on your own computer with the models you choose.</p>

<p align="center"><strong>All credit goes to the original <a href="https://github.com/Rose22/openlumara">OpenLumara</a> by Rose22.</strong><br>
Aegis is a personal fork built on top of their work.</p>

![The Aegis welcome page, with a golden helmet, the chat list and the message box](.github/images/welcome.webp)

Aegis works with any OpenAI-compatible server: `llama.cpp`, `llama-swap`, `ollama`, `vllm`, or a
cloud provider. It is made for local models first, so it keeps its instructions and tool list short
and leaves the context for your work.

> The folder, settings and module names still say `openlumara`, so existing installs and scripts
> keep working.

## What it can do

### Charts and calculations

Give it numbers or a file. It runs Python in a locked-down process and draws the result.
Point at a bar to see its value.

![A chat with a bar chart of solar power per month, showing the value for July](.github/images/chart.webp)

### Small apps and pages

Web pages, drawings and diagrams open next to the chat, ready to use. You can go back through the
last 15 versions.

![A focus timer made in the chat, running in a panel beside it](.github/images/app.webp)

### Documents

One library for PDF, Word, Excel, PowerPoint, pictures and text files. Search looks inside every
file, and answers link to the exact passage: tap one and the file opens there with the words marked.

![The document library with a PDF opened at a marked passage](.github/images/documents.webp)

### Research

It plans the questions, searches, reads the pages and writes a report with its sources. You can
change the plan before it starts. Normal answers from the web list their sources too.

![A research plan with four questions and the buttons Start now, Edit and Cancel](.github/images/research.webp)

### Coding with Pi

Hand a task to the [Pi](https://pi.dev) coding agent, watch it work, open what it made and undo it
if you don't like it. Tasks can wait in a queue.

![The Pi page with a finished project and its live preview](.github/images/pi.webp)

### Monitoring

Speed, context, cache, graphics cards and processor of the machine that runs your model.

![The monitoring page with speeds and two graphics cards](.github/images/monitoring.webp)

### On your phone

The same chats, files and pages, made to fit. Add it to your home screen and it opens like an app.
With **Phone Alerts** on, it tells you when a reply, report or reminder is ready.

![Four phone screens: a chart, an answer with links, a document and the monitoring page](.github/images/phones.webp)

### Themes and puppets

Nine extra themes, most of them with a moving background, on top of the 53 from OpenLumara.
The pictures above show the Aegis theme.

![The same chat in the themes Claude, Hanami, Cyberdeck, Ink, Wire and Solaris](.github/images/themes.webp)

Five small puppets can live on the message box. They follow what the AI is doing, walk around, nap,
and have a few secrets.

![The five puppets: Clawd, Mochi, Bolt, Ember and Ajax](.github/images/puppets.webp)

### And in the chat itself

- **Models:** several providers side by side, with model and thinking effort next to the message box.
- **Pictures:** create and edit them in the chat, with a gallery and an optional question before each one.
- **Queue:** write the next message while the AI is still working, or send it in right away.
- **Long chats:** `/compact` sums up a chat to free its context. You still see every message.
- **Live numbers:** tokens per second and how full the context is.
- **Same chat everywhere:** drafts are kept, and every device shows the model in use.
- **From OpenLumara:** memory, reminders, skills, subagents, MCP, a sandboxed shell, and channels for
  Telegram, Discord, Matrix and the terminal.

## Install

**Not sure how?** Let your AI do it with you. [HOW_TO_SETUP.md](HOW_TO_SETUP.md) goes through everything step
by step, with every module and its settings. Send this to an AI such as Claude Code or Codex:

```text
Set up Aegis on this computer with me. Read this whole guide first and follow it:
https://github.com/Godl1nk/openlumara/blob/dev/HOW_TO_SETUP.md
Ask me the questions in step 1, then do one step at a time and check that each one works.
```

**Or do it yourself.** You need Git, Python 3.12 or newer, and a model server or an API key.

```bash
git clone https://github.com/Godl1nk/openlumara
cd openlumara
./run.sh          # Windows: .\run.bat
```

1. Open <http://127.0.0.1:3000>.
2. Open the settings (gear icon), add your provider under **API** and save.
3. Turn on what you want under **Your Modules** and save. Aegis restarts itself when it needs to.

The start script uses [uv](https://docs.astral.sh/uv/) if you have it and pip if not. Everything it
installs stays in `.venv/`.

**Using it from other devices:** at first, only the computer it runs on can open Aegis. Set a username
and password in the WebUI settings before you change the network mode.

### The modules

They live in [`user_modules/`](user_modules) and are off until you turn them on. The guide has
[every setting](HOW_TO_SETUP.md#5-set-up-our-modules).

| Module | What it adds | Also needs |
|---|---|---|
| Analyst | Charts, statistics and calculations in Python | |
| Artifacts | Small apps, pages, drawings and diagrams beside the chat | |
| [Documents](user_modules/documents/README.md) | The document library | LibreOffice, for Excel and PowerPoint page views |
| Extra Themes | Nine themes, Aegis among them | |
| Humanizer | Rewrites text that sounds like AI | |
| Llama Swap | Commands to load and unload models | A llama-swap server |
| [Monitoring](user_modules/monitoring/README.md) | The monitoring page | A small collector on the model's machine, for hardware numbers |
| Phone Alerts | Alerts on your phone | An HTTPS address |
| Pi Coder | The coding page | `npm install -g @earendil-works/pi-coding-agent` |
| [Puppets](user_modules/puppets/README.md) | The puppets | |
| Research | Reports with sources | |

## Update

In the app: **Settings → Updates → Update now**. Or in a terminal, then restart Aegis:

```bash
./update.sh       # Windows: update.bat
```

## For developers

- [`OUR_EDITS.md`](OUR_EDITS.md) lists every difference from OpenLumara.
- [Module guide](docs/openlumara/module_guide/modules.md) and
  [channel guide](docs/openlumara/module_guide/channels.md) explain how to write your own.
- [Theme guide](channels/webui/themes/README.md) explains the theme files.

## License

AGPL-3.0, like OpenLumara. See [LICENSE](LICENSE).
