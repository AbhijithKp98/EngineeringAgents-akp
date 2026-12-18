# Paraphrase Bubble for macOS

A floating bubble that paraphrases selected text, turns rough notes into AI prompts, explains jargon, and keeps a smart categorized clipboard — in any app (Slack, Teams, Mail, Notes, browsers...). Uses the free Gemini API.

## Setup

1. Get a free key at https://aistudio.google.com/apikey
2. In Terminal, from this folder:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python paraphrase_bubble.py
```

3. On first run, paste your Gemini key when prompted (or run with `GEMINI_API_KEY=... python paraphrase_bubble.py`).

## Start automatically at login

From this folder, run:

```bash
chmod +x install.sh uninstall.sh
./install.sh
```

This creates a venv, installs dependencies, and registers a macOS LaunchAgent
that starts the bubble every time you log in (including after a restart). It
also starts it immediately. To stop it from starting automatically, run
`./uninstall.sh` (this does not touch your saved settings).

Logs, if you ever need them, are at `~/Library/Logs/ParaphraseBubble/`.

## macOS permissions (required, one time)

Copying your selection works by simulating Cmd+C through macOS's own System
Events automation (the same mechanism tools like Keyboard Maestro use), so two
permissions are needed — for whichever app actually runs the Python process
(**Terminal** if you run it with `python paraphrase_bubble.py`, or **iTerm**,
etc.):

1. **System Settings > Privacy & Security > Accessibility** — add Terminal (or
   your terminal app) and turn it on.
2. **System Settings > Privacy & Security > Automation** — find Terminal in
   the list, expand it, and make sure **System Events** is checked. If
   Terminal isn't listed yet, run the app once first — macOS adds it to this
   list (and usually pops up a one-time "Terminal wants to control System
   Events" prompt) the first time it tries to send a keystroke.

After granting both, quit and re-run the script (or `./uninstall.sh && ./install.sh`
if you're using autostart).

**If paraphrasing still says "No text selected" with text selected:**
right-click the bubble and choose **Test copy permission**. It tells you
whether System Events is actually reachable, which is the most common cause —
if it fails, re-check both permissions above (it's common to grant
Accessibility but miss the separate Automation checkbox for System Events, or
to grant permission to the wrong app if you run the script via a symlinked
Python or an IDE's "Run" button rather than from Terminal directly).

## Use

- Select text in any app, then **click the bubble** or press **Ctrl+Option+P**.
  The panel opens with your selection dropped into the input box automatically.
- Or skip OS-level selection entirely: just **paste or type text directly into
  the input box** and click **Run ▸**. This always works, even if selection
  grabbing can't (see troubleshooting below).
- Choose a mode from the top tabs:
  - **Paraphrase** styles: Standard, Simpler, Formal, Casual, Concise.
  - **Turn into a prompt** styles: Clear & direct, Detailed & structured,
    Step-by-step, Assign a role — turns rough notes into a ready-to-use prompt
    for an AI assistant, rather than answering them.
  - **Jargon** styles:
    - **Concise (25-30w)** — crisp 25–30 word explanation of a term or concept.
    - **Long (100-300w)** — deeper 100–300 word explanation with a real-world
      example and clickable reference links.
  - **Clipboard** — automatically saves everything you copy with an
    AI-generated **headline** and **category** (including **Jargon**, Code,
    Link, Email / Message, Prompt, Quote, Task, Data, Note). Search or filter
    by category, switch any item's category, copy/paraphrase items, or click
    **Concise (25-30w)** / **Long (100-300w)** right inside the clipboard
    detail view to learn concepts you've copied (cached locally once generated).
- Switching tabs/styles automatically re-runs on whatever's in the input box.
- **Copy** puts the result on your clipboard. **Replace selection** pastes it
  back over the original selection in the app you triggered from (also via a
  simulated Cmd+V, so it needs the same permissions as above). If you typed
  text manually instead of selecting it, use Copy and paste it yourself.
- Drag the bubble to move it. Right-click it to open the Clipboard, toggle
  automatic clipboard capture, set the API key/model, test permissions, or quit.

### If selection grabbing still doesn't work

Clicking the bubble can momentarily shift which app macOS treats as
"frontmost," which used to send the copy keystroke to the wrong place. The
app now tracks the last real app you were in and explicitly switches back to
it before copying/pasting — right-click the bubble and choose **Test copy
permission** to see which app it last detected and whether System Events is
reachable at all. If it still fails, the input box + **Run ▸** button is a
full working fallback: just paste the text in yourself.

Your clipboard is restored after each selection grab/replace. Settings live in
`~/.paraphrase_bubble.json` and clipboard history lives in
`~/.paraphrase_bubble_clipboard.json`.

## Notes

- Some apps with rich-text editors may paste with slightly different formatting.
- Password fields and apps that block copying will report "No text selected".
- The hotkey is configurable via `"hotkey"` in the config file (pynput syntax, e.g. `<cmd>+<shift>+<space>`).
- Selected/copied text is sent to Google's Gemini API for paraphrasing, jargon explanation, and headline/category classification; avoid using it on sensitive content on the free tier, or uncheck **Capture clipboard automatically** in the bubble's right-click menu when copying secrets.


## Benchmark Results (v2)

Baseline task-set comparison (`python3 benchmark.py --quick`):

| Model | Success | Valid-JSON Rate | Avg Latency | Est. Cost |
|---|---|---|---|---|
| gemini-3.5-flash-lite | 1/1 (100%) | 1/1 (100%) | 1239 ms | $0.000015 |
| gemini-3.1-flash-lite | 1/1 (100%) | 1/1 (100%) | 1424 ms | $0.000011 |
| gemini-flash-lite-latest | 1/1 (100%) | 1/1 (100%) | 675 ms | $0.000015 |
| gemini-3.1-flash-lite-preview | 1/1 (100%) | 1/1 (100%) | 2359 ms | $0.000011 |
| gemini-3-flash-preview | 0/1 (0%) | 0/1 (0%) | 3296 ms | $0.000020 |
| gemma-4-26b-a4b-it | 1/1 (100%) | 1/1 (100%) | 1863 ms | $0.000008 |
