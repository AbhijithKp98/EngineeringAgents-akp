"""JSON schema definitions, validation, and single-retry helper for tokemon."""

import json

RESPONSE_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "result": {"type": "STRING"},
        "notes": {"type": "STRING"},
    },
    "required": ["result"],
}

CLIPBOARD_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "headline": {"type": "STRING"},
        "category": {"type": "STRING"},
    },
    "required": ["headline", "category"],
}


def _strip_fences(raw_text: str) -> str:
    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text


def validate_json_schema(raw_text: str, schema: dict):
    """Validate raw_text as JSON against a minimal Gemini-style schema.

    Returns (True, parsed_dict, None) if valid, else (False, None, error_message).
    """
    if not raw_text or not raw_text.strip():
        return False, None, "Empty response; expected JSON object."
    cleaned = _strip_fences(raw_text)
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as e:
        return False, None, f"Invalid JSON: {e}"

    if not isinstance(data, dict):
        return False, None, f"Expected JSON object, got {type(data).__name__}."

    props = schema.get("properties", {})
    for key in schema.get("required", []):
        if key not in data:
            return False, None, f"Missing required key '{key}'."
        val = data[key]
        expected = props.get(key, {}).get("type", "").upper()
        if expected == "STRING" and (not isinstance(val, str) or not val.strip()):
            return False, None, f"Key '{key}' must be a non-empty string."

    for key, val in data.items():
        if key in props:
            expected = props[key].get("type", "").upper()
            if expected == "STRING" and not isinstance(val, str):
                return False, None, f"Key '{key}' must be a string, got {type(val).__name__}."

    return True, data, None


def call_with_schema_retry(
    call_fn,
    system: str,
    text: str,
    cfg: dict,
    schema: dict,
    max_tokens: int = 2048,
    temperature: float = 0.4,
):
    """Call Gemini with JSON schema, validate reply, and retry once with error on failure.

    Returns (ok: bool, data: dict | None, raw_or_err: str, retried: bool).
    """
    ok, raw = call_fn(
        system,
        text,
        cfg,
        max_tokens=max_tokens,
        temperature=temperature,
        json_mode=True,
        response_schema=schema,
    )
    if ok:
        valid, data, err = validate_json_schema(raw, schema)
        if valid:
            return True, data, raw, False
        err_msg = err
    else:
        err_msg = raw

    retry_text = (
        f"{text}\n\n"
        f"[Previous reply failed validation: {err_msg}. "
        f"Return ONLY valid JSON matching the required schema.]"
    )
    ok2, raw2 = call_fn(
        system,
        retry_text,
        cfg,
        max_tokens=max_tokens,
        temperature=temperature,
        json_mode=True,
        response_schema=schema,
    )
    if not ok2:
        return False, None, raw2, True
    valid2, data2, err2 = validate_json_schema(raw2, schema)
    if valid2:
        return True, data2, raw2, True
    return False, None, f"Validation failed after retry: {err2}", True
