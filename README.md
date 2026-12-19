# Paraphrase Bubble for macOS

A floating widget for any app that paraphrases text, builds AI prompts, explains jargon, and manages a categorized clipboard using the free Gemini API.

## Setup

1. Get a free API key at https://aistudio.google.com/apikey
2. Run in Terminal from the project folder:
   ```bash
   python3 -m venv venv && source venv/bin/activate
   pip install -r requirements.txt
   python paraphrase_bubble.py
   ```
3. Enter your Gemini key when prompted on first launch.

## Auto-Start & Permissions

- **Run at login:** Execute `./install.sh` in the folder (remove with `./uninstall.sh`). Logs are in `~/Library/Logs/ParaphraseBubble/`.
- **macOS Permissions (Required):** Enable Accessibility and Automation (for System Events) for your terminal app in System Settings > Privacy & Security, then restart the script.

## Usage

- Select text anywhere and click the bubble or press **Ctrl+Option+P** (or manually type/paste text and click **Run ▸**).
- **Modes:** Paraphrase (various styles), Turn into a prompt (transforms notes into AI prompts), Jargon (concise or deep explanations), and Clipboard (auto-categorizes copied text with AI headlines).
- **Actions:** Copy results or replace the selected text in the original app. Drag the bubble to reposition; right-click for settings, clipboard history, and tests.
- **Config & Logs:** Settings and history are stored in your home directory (`~/.paraphrase_bubble*.json`). Avoid copying sensitive data since text goes to the Gemini API.

## Benchmark Results (v2)

Baseline task-set comparison (`python3 benchmark.py --quick`):

| Model | Success | Valid-JSON Rate | Avg Latency | Est. Cost |
|---|---|---|---|---|
| gemini-3.5-flash-lite | 1/1 (100%) | 1/1 (100%) | 902 ms | $0.000015 |
| gemini-3.1-flash-lite | 1/1 (100%) | 1/1 (100%) | 995 ms | $0.000011 |
| gemini-flash-lite-latest | 1/1 (100%) | 1/1 (100%) | 1512 ms | $0.000015 |
| gemini-3.1-flash-lite-preview | 1/1 (100%) | 1/1 (100%) | 1260 ms | $0.000011 |
| gemini-3-flash-preview | 0/1 (0%) | 0/1 (0%) | 3948 ms | $0.000017 |
| gemma-4-26b-a4b-it | 0/1 (0%) | 0/1 (0%) | 1741 ms | $0.000000 |
