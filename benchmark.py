"""Baseline task-set benchmark for tokemon across two Gemini models."""

import json
import os
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from schema_validator import RESPONSE_SCHEMA, call_with_schema_retry

# Approximate per-1M token pricing (USD) for comparison
MODEL_PRICING = {
    "gemini-3.5-flash-lite": {"in": 0.10, "out": 0.40},
    "gemini-3.1-flash-lite": {"in": 0.075, "out": 0.30},
    "gemini-flash-lite-latest": {"in": 0.10, "out": 0.40},
    "gemini-3.1-flash-lite-preview": {"in": 0.075, "out": 0.30},
    "gemini-3-flash-preview": {"in": 0.15, "out": 0.60},
    "gemma-4-26b-a4b-it": {"in": 0.05, "out": 0.15},
}

BASELINE_TASKS = [
    {
        "name": "Paraphrase (Formal)",
        "system": "Rewrite the user's text in a formal tone. Return JSON with key 'result'.",
        "text": "hey can u send me the deck before 5pm? thx",
    },
    {
        "name": "Turn into prompt",
        "system": "Turn the user's rough note into a clear AI prompt. Return JSON with key 'result'.",
        "text": "need python script to parse csv and plot bar chart of sales by month",
    },
    {
        "name": "Jargon (Concise)",
        "system": "Explain the term in 25-30 words. Return JSON with key 'result'.",
        "text": "Idempotency",
    },
]


def load_api_key() -> str:
    if os.environ.get("GEMINI_API_KEY"):
        return os.environ["GEMINI_API_KEY"]
    cfg_path = os.path.expanduser("~/.config/paraphrase_bubble/config.json")
    if os.path.exists(cfg_path):
        try:
            with open(cfg_path) as f:
                return json.load(f).get("api_key", "")
        except Exception:
            pass
    return ""


def call_gemini_with_usage(system, text, cfg, max_tokens=512, temperature=0.4, json_mode=True, response_schema=None):
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        + urllib.parse.quote(cfg["model"])
        + ":generateContent"
    )
    gen_cfg = {"maxOutputTokens": max_tokens, "temperature": temperature}
    if json_mode:
        gen_cfg["responseMimeType"] = "application/json"
    if response_schema is not None:
        gen_cfg["responseSchema"] = response_schema
    body = json.dumps({
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": text}]}],
        "generationConfig": gen_cfg,
    }).encode()
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={"content-type": "application/json", "x-goog-api-key": cfg["api_key"]},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read())["error"]["message"]
        except Exception:
            msg = f"HTTP {e.code}"
        return False, msg
    except Exception as e:
        return False, f"Network error: {e}"

    usage = data.get("usageMetadata", {})
    cfg["_last_in_tokens"] = cfg.get("_last_in_tokens", 0) + usage.get("promptTokenCount", 0)
    cfg["_last_out_tokens"] = cfg.get("_last_out_tokens", 0) + usage.get("candidatesTokenCount", 0)

    cand = (data.get("candidates") or [{}])[0]
    out = "".join(p.get("text", "") for p in cand.get("content", {}).get("parts", [])).strip()
    if not out:
        return False, "Empty response"
    return True, out


def run_model_benchmark(model: str, api_key: str, tasks=None):
    tasks = tasks or BASELINE_TASKS
    cfg = {"model": model, "api_key": api_key, "_last_in_tokens": 0, "_last_out_tokens": 0}
    successes = 0
    valid_json_count = 0
    latencies_ms = []

    for task in tasks:
        print(f"  Running [{model}] {task['name']}...", end=" ", flush=True)
        t0 = time.perf_counter()
        ok, data, _raw, _retried = call_with_schema_retry(
            call_gemini_with_usage,
            task["system"],
            task["text"],
            cfg,
            RESPONSE_SCHEMA,
            max_tokens=128,
            temperature=0.4,
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000
        latencies_ms.append(elapsed_ms)
        if ok and data:
            successes += 1
            valid_json_count += 1
            print(f"OK ({elapsed_ms:.0f} ms)", flush=True)
        else:
            print(f"FAILED ({elapsed_ms:.0f} ms): {_raw}", flush=True)

    n = len(tasks)
    pricing = MODEL_PRICING.get(model, {"in": 0.15, "out": 0.60})
    cost_usd = (
        cfg["_last_in_tokens"] * pricing["in"] + cfg["_last_out_tokens"] * pricing["out"]
    ) / 1_000_000
    avg_lat = statistics.mean(latencies_ms) if latencies_ms else 0.0
    return {
        "model": model,
        "success_rate": f"{successes}/{n} ({100 * successes / n:.0f}%)",
        "valid_json_rate": f"{valid_json_count}/{n} ({100 * valid_json_count / n:.0f}%)",
        "avg_latency_ms": f"{avg_lat:.0f} ms",
        "cost_usd": f"${cost_usd:.6f}",
    }


def main():
    api_key = load_api_key()
    if not api_key:
        print("ERROR: No GEMINI_API_KEY found in environment or ~/.config/paraphrase_bubble/config.json")
        return

    models = [
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
        "gemini-flash-lite-latest",
        "gemini-3.1-flash-lite-preview",
        "gemini-3-flash-preview",
        "gemma-4-26b-a4b-it",
    ]
    tasks = BASELINE_TASKS[:1] if "--quick" in sys.argv else BASELINE_TASKS
    results = [run_model_benchmark(m, api_key, tasks=tasks) for m in models]

    print("\n| Model | Success | Valid-JSON Rate | Avg Latency | Est. Cost |")
    print("|---|---|---|---|---|")
    for r in results:
        print(
            f"| {r['model']} | {r['success_rate']} | {r['valid_json_rate']} | "
            f"{r['avg_latency_ms']} | {r['cost_usd']} |"
        )


if __name__ == "__main__":
    main()
