"""Claude call for the concierge (Anthropic Python SDK). One request per reply: the client's data is fetched
beforehand and passed as FACTS, so no tools or agent loop are needed."""
import json
import os
import sys
from typing import Dict, List, Optional, Tuple

import anthropic

from .prompts import SYSTEM_PROMPT

# Model and effort per task (token savings, approved 2026-11-26). Numbers always come from FACTS and the guardrails, so a
# lighter model writes the words; the stronger model is used only when a draft failed the guardrails ("retry").
MODEL = os.environ.get("CONCIERGE_MODEL", "claude-sonnet-5-5")
ESCALATION_MODEL = os.environ.get("CONCIERGE_ESCALATION_MODEL", "claude-opus-5-5")
EFFORT_CHAT = os.environ.get("CONCIERGE_EFFORT_CHAT", os.environ.get("CONCIERGE_EFFORT", "medium"))
EFFORT_REPORT = os.environ.get("CONCIERGE_EFFORT_REPORT", "low")
EFFORT_RETRY = os.environ.get("CONCIERGE_EFFORT_RETRY", "medium")


def settings_for(task: str) -> Tuple[str, str]:
    """(model, effort) for a task: "report" (daily recap), "chat" (client question) or "retry" (guardrail rewrite)."""
    if task == "retry":
        return ESCALATION_MODEL, EFFORT_RETRY
    if task == "report":
        return MODEL, EFFORT_REPORT
    return MODEL, EFFORT_CHAT


USAGE_SINK = None  # set by server.main() to store records in Supabase `llm_usage`


def log_usage(task: str, model: str, usage) -> None:
    """Record tokens and cache hits per call: one JSON line on stderr + Supabase `llm_usage`. No message text."""
    if usage is None:
        return
    fields = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
    rec = {"component": "concierge", "task": task, "model": model}
    rec.update({f: getattr(usage, f, None) for f in fields})
    print(json.dumps({"event": "llm_usage", **rec}), file=sys.stderr)
    if USAGE_SINK:
        try:
            USAGE_SINK(rec)
        except Exception as e:  # noqa: BLE001  usage logging must never break a client reply
            print(f"usage sink failed: {e}", file=sys.stderr)

_client: Optional[anthropic.Anthropic] = None


def client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
    return _client


def generate(facts_text: str, history: List[Dict], instruction: str, task: str = "chat") -> Optional[str]:
    """Return the assistant's text, or None if the model declined or produced no text.

    task: "report" | "chat" | "retry" (picks model and effort, see settings_for).

    history: previous turns [{"role": "user"|"assistant", "content": str}], oldest first (already trimmed).
    instruction: the client's new message, or the daily-report instruction.
    """
    messages = list(history) + [{
        "role": "user",
        "content": f"FACTS (source of truth for this client):\n{facts_text}\n\nCLIENT MESSAGE / TASK:\n{instruction}",
    }]
    model, effort = settings_for(task)
    try:
        response = client().beta.messages.create(
            model=model,
            max_tokens=16000,  # thinking (on by default on these models) counts toward this limit
            # The fixed system prompt (~1k tokens) is above the 512-token minimum, so it is cached across calls.
            system=[{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
            output_config={"effort": effort},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",  # if the model declines, the API retries on a fallback model automatically
            messages=messages,
        )
    except anthropic.RateLimitError:
        return None
    except anthropic.APIStatusError:
        return None
    except anthropic.APIConnectionError:
        return None

    log_usage(task, model, getattr(response, "usage", None))
    if response.stop_reason in ("refusal", "max_tokens"):
        return None  # declined, or cut off mid-reply: never send a truncated answer
    text = "".join(b.text for b in response.content if b.type == "text").strip()
    return text or None
