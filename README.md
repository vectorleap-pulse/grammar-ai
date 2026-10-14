<div align="center">

<img src="resources/icon.png" alt="Grammar AI" width="120" />

# Grammar AI

**A lightweight, FREE-forever desktop grammar corrector and text polisher.**

[![Latest Release](https://img.shields.io/github/v/release/vectorleap-pulse/grammar-ai?label=Download&color=blue&cacheSeconds=86400)](https://github.com/vectorleap-pulse/grammar-ai/releases/latest)
[![Platform](https://img.shields.io/badge/platform-Windows-0078D6?logo=windows&logoColor=white)](https://github.com/vectorleap-pulse/grammar-ai/releases/latest)
[![Python](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)

</div>

---

## Overview

**Grammar AI** is a lightweight desktop application built with Python for grammar correction and text polishing. Tired of premium grammar tools like Grammarly and LanguageTool? Enjoy **FREE FOREVER** grammar correction with the free tier of the [Groq](https://groq.com/) API key.

It has two core modes, each with its own tab and global hotkey: **Polish**, for rewriting text in a chosen tone and goal, and **Translate**, for quick, direct translation.

---

## ✍️ Polish

Rewrite text into one or more **tones**, each generated for several writing **goals** (inform, persuade, clarify, and more) at once.

1. In Settings, choose which **goals** to generate and optionally set a **context** to tailor output to your domain (see [Configuration](#configuration)).
2. Enter or paste text on the **Polish** tab, or select text anywhere and press **Ctrl+Alt+S** to send it there directly. You can also use the **Trigger** button in the app.
3. Select a **tone** and review the generated polished versions.
4. Click **Use** next to the version you want, to paste it back where you copied it from.

Every polished result is saved to **History** for later reference.

While a run is in progress its button turns into **Stop**. Starting a new Polish or Translate
terminates the one still running, and so does **Clear**.

<div align="center">

<img src="media/feat-polish.png" alt="Polish tab" width="420" />

_The Polish tab, with several goals generated at once for the chosen tone._

</div>

### Cross-lingual polishing

Choose a **Polish language** in Settings and Grammar AI translates any source language into it before polishing.

<div align="center">

<img src="media/cfg-polish-langs.png" alt="Polish language selection" width="420" />

_Pick from a curated list of languages - or type any language the model understands._

</div>

- The model translates any source language into the selected Polish language before polishing.
- If you choose **English**, the app polishes text using American English conventions.
- If you choose another language, the app writes polished text naturally in that language.

---

## 🌐 Translate

Need a straight translation without a tone/goal rewrite? The **Translate** tab is a dedicated mode for that, separate from Polish.

1. Enter or paste text on the **Translate** tab, or select text anywhere and press **Ctrl+Alt+D** to send it there directly.
2. Pick a **target language** from the dropdown - your choice is remembered independently of the Polish tab's language.
3. Click **Translate** (or use the hotkey) to get the translated text, then **Copy** it to your clipboard.

Translations are not written to the History log; only Polish results are saved there.

<div align="center">

<img src="media/feat-trans.png" alt="Translate tab" width="420" />

_The Translate tab, for quick, direct translation._

</div>

The **Translate language** can also be set in advance from Settings:

<div align="center">

<img src="media/cfg-ui-translate-langs.png" alt="Translate language selection" width="420" />

_Choose a default target language for the Translate tab._

</div>

---

## Localized Interface

The whole interface is localized, so you can use Grammar AI in your own language.

<div align="center">

<img src="media/cfg-ui-langs.png" alt="Interface language selection" width="420" />

_Switch the interface language independently of the Polish and Translate languages._

</div>

<table>
  <tr>
    <td align="center">
      <img src="media/ui-spanish.png" alt="Spanish interface" width="320" /><br/>
      <sub><b>Español</b></sub>
    </td>
    <td align="center">
      <img src="media/ui-french.png" alt="French interface" width="320" /><br/>
      <sub><b>Français</b></sub>
    </td>
  </tr>
</table>

---

## Configuration

Settings offers two **LLM authentication** methods:

- **LLM API Key based** (the default): any OpenAI-compatible provider, including OpenAI,
  Anthropic, Google, and more. Enter a base URL, model, and API key.
- **Local Claude based**: uses the [Claude Code](https://claude.ai/code) CLI already installed
  and signed in on your PC, with your own Claude subscription or login. No API key is stored in
  Grammar AI.

### Example Configuration ([Groq](https://groq.com/) Free Tier)

- **Base URL**: `https://api.groq.com/openai/v1/`
- **Model**: `openai/gpt-oss-120b`
- **API Key**: `YOUR_GROQ_API_KEY`

### Example Configuration (OpenAI)

- **Base URL**: `https://api.openai.com/v1`
- **Model**: `gpt-5.4-mini`
- **API Key**: `YOUR_OPENAI_API_KEY`

To configure:

1. Launch the application.
2. Open Settings and enter your API configuration.

### Local Claude

1. Install Claude Code from [claude.ai/code](https://claude.ai/code) (the native installer, which
   puts `claude.exe` in `~/.local/bin`, or any install whose `claude.exe` is on your PATH).
2. Run `claude` once in a terminal and sign in.
3. In Settings, set **LLM authentication** to **Local Claude based** and pick a **Claude model**:
   - **Haiku** (default): fastest, best for everyday polishing and translation.
   - **Sonnet**: balanced speed and quality.
   - **Opus**: most capable, but slowest. For nuanced or long text.
4. Click **Test Connection** to check that Claude Code is found and signed in.

Grammar AI keeps up to two Claude Code processes running in the background (one for Polish, one
for Translate) so each request skips the CLI's startup time. They are closed when you quit, or
when you switch back to the API key method.

### Human-like options

Both are off by default and live in Settings:

- **Type like a human when applying**: **Use** types the result into your app letter by letter,
  with uneven pauses and the occasional typo it backspaces and fixes, instead of pasting it at
  once. **Typing speed** (Normal, Fast, Super fast) sets how quickly: Normal is about nine
  characters a second, Fast twice that, Super fast five times. Switching to another window (or pressing a Grammar AI hotkey) while it types stops it; a
  tray notification tells you, and the full text is left on your clipboard so you can paste it
  yourself. Because it really types, apps that react to typing
  (auto-closing brackets, emoji or markdown shortcuts, autocorrect) will react to it too.
- **Human-written output**: Polish and Translate results read as typed by a person rather than
  polished by AI - uneven rhythm and plain words. Once in a while a small slip (a typo, a missing
  comma) is left in; most results have none.

---

## Installation

### Prebuilt Release (Windows)

**[⬇️ Download latest release →](https://github.com/vectorleap-pulse/grammar-ai/releases/latest)**

All releases: [github.com/vectorleap-pulse/grammar-ai/releases](https://github.com/vectorleap-pulse/grammar-ai/releases)

### From Source

1. Clone the repository.
2. Install dependencies: `uv sync`
3. Build the UI (needs [Node.js](https://nodejs.org/) + `pnpm`): `cd frontend && pnpm install && pnpm build`
4. Run: `uv run python main.py`

### Building from Source

To build a standalone executable:

1. Install dependencies including build tools: `uv sync --extra dev`
2. Run the build script (it builds the UI via `pnpm` first, then packages with PyInstaller):
   - Release build: `python build.py` or `build.bat`
   - Debug build (with console): `python build.py --debug` or `build.bat debug`
3. The executable will be created in the `build/grammar-ai/` folder.

---

## Tech Stack

- Python 3.12
- `pywebview` (embedded WebView2) hosting a React + TypeScript UI, built with Vite, Tailwind v4,
  and shadcn components
- `openai`-compatible AI integration
- `claude-agent-sdk` for the Local Claude method (drives your installed `claude.exe`)
- `pyautogui` and `pyperclip` for global hotkey capture and Polish's "Use" paste-back (both via clipboard + simulated keystrokes)
- `pystray` and `Pillow` for system tray
- `loguru` for logging
- `pydantic` for schema validation
- `ruff` and `mypy` for linting

---

## How capture and paste-back work

**Polish and Translate** both capture the focused control's text via your system clipboard and
simulated Ctrl+C (selecting all text first if nothing is selected), restoring your previous
clipboard contents afterward. This trades a brief, restored clipboard touch for broad
compatibility across apps that don't expose text via accessibility APIs.

**Polish's "Use"** writes the result back the same way: it refocuses the original window, reads
its current content via select-all + copy, swaps in the polished text, then writes it back via
select-all + paste - restoring your clipboard contents afterward. If the original window can't be
brought back to the foreground, Grammar AI falls back to copying the result to your clipboard
instead, so you can paste it manually. **Translate** has no paste-back; its output is
Copy-button-only. Clipboard is otherwise only touched when you explicitly click a "Copy" button.

---

## Storage

- Local SQLite database and log files are stored in `~/.grammar-ai/`.
- History entries include original text, polished text, tone, and timestamp.
- API keys are stored locally in the app database. The Local Claude method stores no key; Claude
  Code keeps its own login.

---

## Project Files

- `main.py` - application entry point
- `app/` - core application modules (`app/ui/webview/web/` is the built UI - generated by
  `frontend/`, not committed)
- `frontend/` - React + TypeScript UI source (Vite/Tailwind/shadcn)
- `pyproject.toml` - project metadata, dependencies, and linting configuration
- `build.py` - builds the UI, then packages with PyInstaller

---

## Support

If you found this helpful, please ⭐ **star this repository** and 👤 **follow me**!
