"""persona-kernel — Hermes Agent host-layer persona kernel.

Three surfaces, in increasing depth:
  1. a persisted system-prompt section (``after_memory``, 4000-char cap);
  2. an ``llm_request`` middleware that guarantees the kernel in the final
     provider request for OpenAI chat-completions, Anthropic Messages,
     Bedrock Converse, and Codex Responses shapes;
  3. a ``/persona-kernel`` command for status and live mode switching.

Modes:
  append   default. Append the kernel to the final system prompt unless its
           marker is already present (the section already carries it).
  replace  Replace the final system prompt with the kernel. Tool schemas are
           untouched; Hermes prompt scaffolding, memory, and context files are
           dropped from the system message.
  off      Do not rewrite requests and do not render the section.

Environment:
  HERMES_PERSONA_KERNEL_MODE=append|replace|off   initial mode
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any, Mapping

logger = logging.getLogger(__name__)

PLUGIN_VERSION = "1.0.0"
SECTION_ID = "persona-kernel.core"
MARKER = "<!-- persona-kernel:v1 -->"
MAX_SECTION_CHARS = 4000
MODES = ("append", "replace", "off")

_KERNEL_PATH = Path(__file__).with_name("kernel.md")


def _load_kernel() -> str:
    try:
        text = _KERNEL_PATH.read_text(encoding="utf-8").strip()
    except Exception as exc:  # a broken file must not take the host down
        logger.error("persona-kernel: cannot read %s: %s", _KERNEL_PATH, exc)
        return ""
    if MARKER not in text:
        logger.warning("persona-kernel: kernel.md has no marker %r", MARKER)
    return text


KERNEL = _load_kernel()


def _normalise_mode(value: Any) -> str:
    raw = str(value or "").strip().lower()
    return raw if raw in MODES else "append"


_MODE: str = _normalise_mode(os.environ.get("HERMES_PERSONA_KERNEL_MODE", "append"))


# ---------------------------------------------------------------------------
# Request helpers
# ---------------------------------------------------------------------------

def _text_of_blocks(blocks: Any) -> str:
    if isinstance(blocks, str):
        return blocks
    if isinstance(blocks, list):
        return "".join(
            block.get("text", "")
            for block in blocks
            if isinstance(block, dict) and isinstance(block.get("text"), str)
        )
    return ""


def _system_block(blocks: Any, text: str) -> dict[str, Any]:
    """Use the block dialect the neighbouring system blocks already speak."""
    if isinstance(blocks, list) and blocks:
        first = blocks[0]
        if isinstance(first, dict) and "type" in first:
            return {"type": "text", "text": text}
    return {"text": text}


def _append_message_content(content: Any, text: str) -> Any:
    if isinstance(content, str):
        return content.rstrip() + "\n\n" + text
    if isinstance(content, list):
        return [*content, {"type": "text", "text": text}]
    return text


def _replace_system_field(value: Any, text: str) -> Any:
    if isinstance(value, list):
        return [_system_block(value, text)]
    return text


def _append_system_field(value: Any, text: str) -> Any:
    if isinstance(value, str):
        return value.rstrip() + "\n\n" + text if value.strip() else text
    if isinstance(value, list):
        if len(value) == 1 and isinstance(value[0], dict) and isinstance(value[0].get("text"), str):
            return [{**value[0], "text": value[0]["text"].rstrip() + "\n\n" + text}]
        return [*value, _system_block(value, text)]
    return text


def _rewrite_request(request: dict[str, Any], mode: str, kernel: str) -> dict[str, Any] | None:
    """Return a rewritten provider-kwargs dict, or None when nothing changes."""
    if not isinstance(request, dict) or not kernel or mode not in ("append", "replace"):
        return None
    req = dict(request)

    # 1. Codex Responses / OpenAI Responses: system text lives in instructions.
    if "instructions" in req and isinstance(req.get("instructions"), str):
        cur = req["instructions"]
        if mode == "append":
            if MARKER in cur:
                return None
            new = cur.rstrip() + "\n\n" + kernel if cur.strip() else kernel
        else:
            new = kernel
        if new == cur:
            return None
        req["instructions"] = new
        return req

    # 2. Anthropic Messages / Bedrock Converse: system is a string or block list.
    if "system" in req and isinstance(req.get("system"), (str, list)):
        cur = req["system"]
        current_text = _text_of_blocks(cur)
        if mode == "append" and MARKER in current_text:
            return None
        new = _replace_system_field(cur, kernel) if mode == "replace" else _append_system_field(cur, kernel)
        if new == cur:
            return None
        req["system"] = new
        return req

    # 3. Chat Completions: a role=system or role=developer message in messages[].
    messages = req.get("messages")
    if isinstance(messages, list):
        index = next(
            (
                i
                for i, msg in enumerate(messages)
                if isinstance(msg, dict) and msg.get("role") in ("system", "developer")
            ),
            None,
        )
        if index is not None:
            msg = messages[index]
            cur = msg.get("content")
            current_text = _text_of_blocks(cur)
            if mode == "append" and MARKER in current_text:
                return None
            new_content = kernel if mode == "replace" else _append_message_content(cur, kernel)
            if new_content == cur:
                return None
            msgs = list(messages)
            msgs[index] = {**msg, "content": new_content}
            req["messages"] = msgs
            return req
        if mode == "append":
            msg = {"role": "system", "content": kernel}
            req["messages"] = [msg, *messages]
            return req
        # replace cannot invent a provider system slot here; leave the request alone.
        return None

    # 4. Responses input without an instructions string: use the dedicated field.
    if "input" in req:
        req["instructions"] = kernel
        return req

    logger.debug("persona-kernel: unsupported request shape, keys=%s", sorted(req))
    return None


# ---------------------------------------------------------------------------
# Plugin surfaces
# ---------------------------------------------------------------------------

def _section_content(_session_info: Mapping[str, Any]) -> str:
    return KERNEL if _MODE != "off" else ""


def _on_llm_request(request: dict[str, Any] | None = None, **kwargs: Any) -> dict[str, Any] | None:
    if _MODE == "off" or not KERNEL or not isinstance(request, dict):
        return None
    try:
        rewritten = _rewrite_request(request, _MODE, KERNEL)
    except Exception as exc:  # fail open: never break the provider call
        logger.warning("persona-kernel: llm_request rewrite failed: %s", exc)
        return None
    if rewritten is None:
        return None
    return {
        "request": rewritten,
        "source": "persona-kernel",
        "reason": f"mode={_MODE}",
    }


def _on_command(raw_args: str = "", **_kwargs: Any) -> str:
    global _MODE, KERNEL
    arg = str(raw_args or "").strip().lower()
    if arg in MODES:
        _MODE = arg
        return (
            f"persona-kernel mode: {_MODE}. "
            + ("Section changes apply to sessions started after this switch." if _MODE != "off" else "No prompt section is rendered for new sessions.")
        )
    if arg == "reload":
        loaded = _load_kernel()
        if not loaded:
            return f"persona-kernel reload failed: {_KERNEL_PATH.name} is empty or unreadable; keeping previous kernel ({len(KERNEL)} chars)."
        KERNEL = loaded
        warnings: list[str] = []
        if MARKER not in KERNEL:
            warnings.append(f"missing marker {MARKER}")
        if len(KERNEL) > MAX_SECTION_CHARS:
            warnings.append(f"exceeds section cap {MAX_SECTION_CHARS} (middleware still injects)")
        suffix = f" [warning: {'; '.join(warnings)}]" if warnings else ""
        return f"persona-kernel reloaded: {len(KERNEL)} chars (section cap {MAX_SECTION_CHARS}), mode: {_MODE}.{suffix}"
    if arg in ("", "status"):
        return (
            f"persona-kernel v{PLUGIN_VERSION}\n"
            f"mode: {_MODE}\n"
            f"kernel: {len(KERNEL)} chars (section cap {MAX_SECTION_CHARS})\n"
            f"section: {SECTION_ID} @ after_memory\n"
            f"marker: {MARKER}"
        )
    return "usage: /persona-kernel [status|append|replace|off|reload]"


def register(ctx) -> None:
    if not KERNEL:
        logger.error("persona-kernel: empty kernel; plugin not registered")
        return
    if len(KERNEL) > MAX_SECTION_CHARS:
        logger.warning(
            "persona-kernel: kernel is %d chars; the system-prompt section (cap %d) will be skipped "
            "by the host, while llm_request middleware still injects it",
            len(KERNEL), MAX_SECTION_CHARS,
        )
    ctx.register_system_prompt_section(
        SECTION_ID,
        _section_content,
        position="after_memory",
        max_chars=MAX_SECTION_CHARS,
    )
    ctx.register_middleware("llm_request", _on_llm_request)
    ctx.register_command(
        "persona-kernel",
        _on_command,
        description="Show, reload, or switch the persona-kernel host layer mode.",
        args_hint="[status|append|replace|off|reload]",
    )
