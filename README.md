# Tokemon (Paraphrase Bubble for macOS)

A lightweight floating macOS bubble that paraphrases selected text, turns rough notes into AI prompts, explains jargon, and maintains a smart categorized clipboard — in any app (Slack, Teams, Mail, Notes, browsers, etc.). Powered by the Gemini API with streaming, JSON schema validation + retry, and local caching.

---

## Features

- **Paraphrase** — Rewrite selected text in *Standard*, *Simpler*, *Formal*, *Casual*, or *Concise* styles.
- **Turn into a Prompt** — Convert rough notes into ready-to-use AI prompts (*Clear & direct*, *Detailed & structured*, *Step-by-step*, *Assign a role*).
- **Jargon Explainer** — Get a *Concise (25–30w)* or *Long (100–300w)* explanation with real-world examples and reference links.
- **Smart Clipboard** — Automatically captures copied items with AI-generated headlines and categories (*Jargon*, *Code*, *Link*, *Email / Message*, *Prompt*, *Quote*, *Task*, *Data*, *Note*), with search, filtering, and local caching.
- **Global Hotkey & Floating Bubble** — Trigger with **Ctrl+Option+P** or by clicking the floating bubble, with **Copy** or **Replace selection** actions.

---

## Project Structure

```text
.
├── paraphrase_bubble.py   # Main macOS floating bubble app & UI
├── clipboard_store.py     # Local clipboard history & category persistence
├── schema_validator.py    # Gemini JSON schema validation + retry logic
├── benchmark.py           # Model latency, JSON validity, and cost benchmark
├── install.sh             # Sets up venv, dependencies, and LaunchAgent autostart
├── uninstall.sh           # Removes LaunchAgent autostart
├── requirements.txt       # Python dependencies
├── assets/
│   └── icon.png           # App / bubble icon
└── .gitignore
```

---

## Quick Start

1. Get a free Gemini API key at [Google AI Studio](https://aistudio.google.com/apikey).
2. Run from this directory:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python paraphrase_bubble.py
```

3. On first run, paste your Gemini API key when prompted (or pass `GEMINI_API_KEY=... python paraphrase_bubble.py`).

### Start Automatically at Login

```bash
chmod +x install.sh uninstall.sh
./install.sh
```

This creates a `venv`, installs dependencies, and registers a macOS `LaunchAgent` that starts the bubble at login and launches it immediately.
To stop autostart:

```bash
./uninstall.sh
```

Logs are written to `~/Library/Logs/ParaphraseBubble/`.

---

## macOS Permissions (One-Time Setup)

Selection grabbing and replacement simulate `Cmd+C` / `Cmd+V` via macOS **System Events**. Grant both permissions to the app running Python (e.g. **Terminal** or **iTerm**):

1. **System Settings > Privacy & Security > Accessibility** — add your terminal app and enable it.
2. **System Settings > Privacy & Security > Automation** — expand your terminal app and enable **System Events**.

After granting both, restart the app (or run `./uninstall.sh && ./install.sh`).
If selection grabbing still reports *"No text selected"*, right-click the bubble and choose **Test copy permission** to diagnose, or paste text directly into the input box and click **Run ▸**.

---

## Configuration & Data

- **Settings**: `~/.paraphrase_bubble.json` (hotkey is configurable via `"hotkey"` in `pynput` syntax, e.g. `<cmd>+<shift>+<space>`).
- **Clipboard history**: `~/.paraphrase_bubble_clipboard.json`.
- **Privacy**: Selected/copied text is sent to Google's Gemini API. Uncheck **Capture clipboard automatically** in the bubble's right-click menu when copying sensitive data.

---

## Benchmark (v2)

Run the quick baseline benchmark:

```bash
python3 benchmark.py --quick
```

| Model | Success | Valid-JSON Rate | Avg Latency | Est. Cost |
|---|---|---|---|---|
| `gemini-3.5-flash-lite` | 1/1 (100%) | 1/1 (100%) | 1239 ms | $0.000015 |
