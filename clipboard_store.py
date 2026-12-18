"""Local persistent clipboard history store with heuristic + AI metadata."""
from __future__ import annotations
import json
import re
import sys
import threading
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse

CLIPBOARD_PATH = Path.home() / ".paraphrase_bubble_clipboard.json"
MAX_CLIPBOARD_ITEMS = 200

DEFAULT_CATEGORIES = [
    "Jargon",
    "Code",
    "Link",
    "Email / Message",
    "Prompt",
    "Quote",
    "Task",
    "Data",
    "Note",
]

TIME_FILTERS = [
    "All time",
    "Last hour",
    "Today",
    "Yesterday",
    "Last 7 days",
    "Last 30 days",
]

_URL_RE = re.compile(r"^https?://\S+$", re.IGNORECASE)
_CODE_HINTS = (
    "def ",
    "class ",
    "import ",
    "from ",
    "function ",
    "const ",
    "let ",
    "var ",
    "SELECT ",
    "INSERT ",
    "UPDATE ",
    "CREATE TABLE",
    "=>",
    "#!/",
    "```",
)


def _clean_whitespace(text: str) -> str:
    return " ".join(text.split())


def format_short_datetime(iso_str: str, now: datetime | None = None) -> str:
    """Format an ISO timestamp into a compact human-readable datetime."""
    if not iso_str:
        return ""
    try:
        dt = datetime.fromisoformat(iso_str)
    except Exception:
        return iso_str[:16].replace("T", " ")
    ref = now or datetime.now()
    time_part = dt.strftime("%H:%M")
    if dt.date() == ref.date():
        return f"Today {time_part}"
    if dt.date() == (ref.date() - timedelta(days=1)):
        return f"Yesterday {time_part}"
    return dt.strftime("%b %d, %H:%M")


def matches_time_filter(iso_str: str, time_filter: str, now: datetime | None = None) -> bool:
    """Return True if iso_str falls inside the requested time_filter window."""
    if not time_filter or time_filter == "All time":
        return True
    if not iso_str:
        return False
    try:
        dt = datetime.fromisoformat(iso_str)
    except Exception:
        return False
    ref = now or datetime.now()
    if time_filter == "Last hour":
        return dt >= ref - timedelta(hours=1)
    if time_filter == "Today":
        return dt.date() == ref.date()
    if time_filter == "Yesterday":
        return dt.date() == (ref.date() - timedelta(days=1))
    if time_filter == "Last 7 days":
        return dt >= ref - timedelta(days=7)
    if time_filter == "Last 30 days":
        return dt >= ref - timedelta(days=30)
    return True


def heuristic_classify(text: str) -> tuple[str, str]:
    """Return a fast local (headline, category) before AI classification finishes."""
    stripped = text.strip()
    if not stripped:
        return "Empty snippet", "Note"

    if _URL_RE.match(stripped):
        parsed = urlparse(stripped)
        host = parsed.netloc.removeprefix("www.")
        path = parsed.path.strip("/")
        if path:
            short_path = path if len(path) <= 28 else path[:25] + "…"
            headline = f"{host}/{short_path}"
        else:
            headline = host or "Web link"
        return headline, "Link"

    if any(tok in stripped for tok in _CODE_HINTS) or (
        "\n" in stripped and any(ch in stripped for ch in ("{", "}", ";"))
    ):
        first_line = stripped.splitlines()[0].strip()
        headline = first_line[:48] + ("…" if len(first_line) > 48 else "")
        return headline or "Code snippet", "Code"

    words = stripped.split()
    if "\n" not in stripped and 1 <= len(words) <= 4 and len(stripped) <= 48:
        if not stripped.endswith((".", "!", "?")):
            return stripped, "Jargon"

    flat = _clean_whitespace(stripped)
    if len(flat) <= 50:
        headline = flat
    else:
        cut = flat[:50].rsplit(" ", 1)[0]
        headline = (cut or flat[:50]) + "…"

    if "@" in stripped and len(words) <= 6 and "\n" not in stripped:
        return headline, "Email / Message"

    return headline, "Note"


class ClipboardStore:
    """Thread-safe JSON-backed clipboard history."""

    def __init__(self, path: Path = CLIPBOARD_PATH, max_items: int = MAX_CLIPBOARD_ITEMS):
        self.path = Path(path)
        self.max_items = max_items
        self._lock = threading.RLock()
        self.items: list[dict] = []
        self.load()

    def load(self):
        with self._lock:
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(raw, list):
                    self.items = [it for it in raw if isinstance(it, dict) and it.get("text")]
                else:
                    self.items = []
            except Exception:
                self.items = []

    def save(self):
        with self._lock:
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                self.path.write_text(
                    json.dumps(self.items, indent=2, ensure_ascii=False),
                    encoding="utf-8",
                )
                self.path.chmod(0o600)
            except Exception as e:
                print("Could not save clipboard history:", e, file=sys.stderr)

    def add(self, text: str) -> tuple[dict, bool]:
        """Add copied text or bump existing match to top.

        Returns (item, needs_ai_classification).
        """
        if not text or not text.strip():
            raise ValueError("Cannot store empty clipboard text")

        now = datetime.now().isoformat(timespec="seconds")
        with self._lock:
            if self.items and self.items[0].get("text") == text:
                return self.items[0], False

            for idx, existing in enumerate(self.items):
                if existing.get("text") == text:
                    item = self.items.pop(idx)
                    item["created_at"] = now
                    self.items.insert(0, item)
                    self.save()
                    needs_ai = not item.get("ai_classified", False)
                    return item, needs_ai

            headline, category = heuristic_classify(text)
            item = {
                "id": uuid.uuid4().hex[:12],
                "text": text,
                "headline": headline,
                "category": category,
                "created_at": now,
                "ai_classified": False,
                "jargon_concise": "",
                "jargon_long": "",
            }
            self.items.insert(0, item)
            if len(self.items) > self.max_items:
                self.items = self.items[: self.max_items]
            self.save()
            return item, True

    def get(self, item_id: str) -> dict | None:
        with self._lock:
            for it in self.items:
                if it.get("id") == item_id:
                    return dict(it)
            return None

    def update_metadata(
        self,
        item_id: str,
        headline: str | None = None,
        category: str | None = None,
        ai_classified: bool | None = None,
    ) -> bool:
        with self._lock:
            for it in self.items:
                if it.get("id") == item_id:
                    if headline is not None and headline.strip():
                        it["headline"] = headline.strip()
                    if category is not None and category.strip():
                        it["category"] = category.strip()
                    if ai_classified is not None:
                        it["ai_classified"] = ai_classified
                    self.save()
                    return True
            return False

    def update_jargon(self, item_id: str, style_key: str, explanation: str) -> bool:
        field = "jargon_concise" if style_key == "concise" else "jargon_long"
        with self._lock:
            for it in self.items:
                if it.get("id") == item_id:
                    it[field] = explanation
                    self.save()
                    return True
            return False

    def delete(self, item_id: str) -> bool:
        with self._lock:
            before = len(self.items)
            self.items = [it for it in self.items if it.get("id") != item_id]
            if len(self.items) != before:
                self.save()
                return True
            return False

    def clear(self):
        with self._lock:
            self.items = []
            self.save()

    def categories(self) -> list[str]:
        with self._lock:
            counts: dict[str, int] = {}
            for it in self.items:
                cat = (it.get("category") or "Note").strip()
                counts[cat] = counts.get(cat, 0) + 1
            ordered = ["All", "Jargon"]
            others = sorted((c for c in counts if c != "Jargon"), key=lambda c: (-counts[c], c.lower()))
            ordered.extend(others)
            return ordered

    def filter(
        self,
        query: str = "",
        category: str = "All",
        time_filter: str = "All time",
        now: datetime | None = None,
    ) -> list[dict]:
        q = (query or "").strip().lower()
        cat = (category or "All").strip()
        with self._lock:
            out = []
            for it in self.items:
                if cat != "All" and (it.get("category") or "Note").lower() != cat.lower():
                    continue
                if not matches_time_filter(it.get("created_at", ""), time_filter, now=now):
                    continue
                if q:
                    hay = " ".join([
                        it.get("headline", ""),
                        it.get("category", ""),
                        it.get("text", ""),
                    ]).lower()
                    if q not in hay:
                        continue
                out.append(dict(it))
            return out
