#!/usr/bin/env python3
"""Vault MCP server: capture_to_vault tool for Claude.ai Web / Desktop.

Follows the convention at $WISSENSVAULT/conventions/capture-format.md.
Validates and writes captures into $WISSENSVAULT/inbox/captures/.
"""

import os
import re
from datetime import datetime
from pathlib import Path

from fastmcp import FastMCP

WISSENSVAULT = Path(os.environ.get("WISSENSVAULT", str(Path.home() / "Vaults" / "notizen")))
CAPTURES_DIR = WISSENSVAULT / "inbox" / "captures"

ALLOWED_SOURCES = {"claude-ai-web", "claude-ai-mobile", "manual"}

mcp = FastMCP("vault")


def _slugify(text: str, max_len: int = 60) -> str:
    """Normalise to kebab-case, ASCII-lowercase, word-boundary-aware truncation."""
    transliterations = {
        "ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss",
        "Ä": "ae", "Ö": "oe", "Ü": "ue",
        "é": "e", "è": "e", "ê": "e", "ë": "e",
        "á": "a", "à": "a", "â": "a", "ã": "a", "å": "a",
        "í": "i", "ì": "i", "î": "i", "ï": "i",
        "ó": "o", "ò": "o", "ô": "o", "õ": "o",
        "ú": "u", "ù": "u", "û": "u",
        "ñ": "n", "ç": "c",
    }
    text = text.lower()
    for k, v in transliterations.items():
        text = text.replace(k, v)
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    if len(text) <= max_len:
        return text.rstrip("-")
    truncated = text[:max_len]
    last_dash = truncated.rfind("-")
    if last_dash > max_len // 2:
        truncated = truncated[:last_dash]
    return truncated.rstrip("-")


def _word_count(text: str) -> int:
    return len(text.split())


@mcp.tool()
def capture_to_vault(
    topic: str,
    kontext: str,
    inhalt: str,
    source: str = "claude-ai-web",
    tags: list[str] | None = None,
    project: str = "",
    verbindungen: list[str] | None = None,
    offene_fragen: list[str] | None = None,
    session_date: str | None = None,
    session_ref: str | None = None,
) -> str:
    """Write a capture-worthy thought into the user's Obsidian vault.

    Follows the convention defined at $WISSENSVAULT/conventions/capture-format.md.

    Args:
        topic: 2-4 words, central topic (normalised to kebab-case).
        kontext: 1-2 sentences on the situation that produced the insight.
        inhalt: The distilled content, 50-300 words. Third person if
                produced from a session; first person only if the user
                spoke explicitly.
        source: One of "claude-ai-web" (default), "claude-ai-mobile",
                "manual".
        session_date: Optional "YYYY-MM-DD". Default: today. Set only when
                the underlying session occurred on a different day
                (e.g. mobile session before sync).
        session_ref: Optional session ID/URL if the chat surface has a
                stable reference.
        tags: Flat list, kebab-case, thematic.
        project: Optional. Logical grouping/meta-session name.
        verbindungen: List of wikilinks (only to existing notes).
        offene_fragen: List of unresolved questions.

    Returns:
        Path to the written file or an error message.
    """
    if source not in ALLOWED_SOURCES:
        return f"ERROR: source '{source}' invalid; allowed: {sorted(ALLOWED_SOURCES)}"

    wc = _word_count(inhalt)
    if wc < 50 or wc > 300:
        return f"ERROR: inhalt has {wc} words; convention requires 50-300"

    topic_slug = _slugify(topic)
    if not topic_slug:
        return "ERROR: topic did not yield a valid kebab-case slug"

    tags = tags or []
    verbindungen = verbindungen or []
    offene_fragen = offene_fragen or []

    today = datetime.now().strftime("%Y-%m-%d")
    session_time = datetime.now().strftime("%Y-%m-%d %H:%M")

    # session_date: explicit if provided, otherwise today
    if session_date is None:
        session_date = today
    elif not re.match(r"^\d{4}-\d{2}-\d{2}$", session_date):
        return f"ERROR: session_date '{session_date}' does not match pattern YYYY-MM-DD"

    fm_lines = [
        "---",
        f"created: {today}",
        "type: capture",
        f"source: {source}",
        f"session_date: {session_date}",
        f"topic: {topic_slug}",
    ]
    if project:
        fm_lines.append(f"project: {project}")
    if tags:
        fm_lines.append(f"tags: [{', '.join(tags)}]")
    if session_ref:
        fm_lines.append(f"session_ref: {session_ref}")
    fm_lines.append("status: raw")
    fm_lines.append("---")

    verbindungen_body = "\n".join(f"- [[{v}]]" for v in verbindungen)
    offene_fragen_body = "\n".join(f"- {q}" for q in offene_fragen)

    body = (
        f"\n## Kontext\n{kontext.strip()}\n\n"
        f"## Inhalt\n{inhalt.strip()}\n\n"
        f"## Verbindungen\n{verbindungen_body}\n\n"
        f"## Offene Fragen\n{offene_fragen_body}\n\n"
        f"## Quelle\n- Session: {session_time}\n- Plattform: {source}\n"
    )

    content = "\n".join(fm_lines) + body

    # Collision: loop until a free filename is found
    filename = f"{today}-{topic_slug}.md"
    outfile = CAPTURES_DIR / filename
    collision_counter = 2
    while outfile.exists():
        filename = f"{today}-{topic_slug}-{collision_counter}.md"
        outfile = CAPTURES_DIR / filename
        collision_counter += 1
        if collision_counter > 20:
            return f"ERROR: too many collisions for {today}-{topic_slug}"

    CAPTURES_DIR.mkdir(parents=True, exist_ok=True)
    outfile.write_text(content, encoding="utf-8")

    return f"Capture written: {outfile} ({wc} words of inhalt)"


@mcp.tool()
def list_recent_captures(limit: int = 10) -> str:
    """List the most recently written captures.

    Useful for orienting the model on what has already been captured.

    Args:
        limit: Return at most this many entries (default 10).
    Returns:
        List as markdown text.
    """
    if not CAPTURES_DIR.exists():
        return "No captures found."

    files = sorted(CAPTURES_DIR.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True)[:limit]
    if not files:
        return "No captures found."

    lines = [f"{f.stem} ({datetime.fromtimestamp(f.stat().st_mtime).strftime('%Y-%m-%d %H:%M')})" for f in files]
    return "Recent captures:\n" + "\n".join(f"- {l}" for l in lines)


@mcp.tool()
def read_capture_convention() -> str:
    """Return the current capture-format convention.

    Useful for the model to read the spec before calling capture_to_vault.
    """
    convention_path = WISSENSVAULT / "conventions" / "capture-format.md"
    if not convention_path.exists():
        return f"ERROR: convention not found at {convention_path}"
    return convention_path.read_text(encoding="utf-8")


if __name__ == "__main__":
    mcp.run()
