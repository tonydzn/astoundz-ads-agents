"""Claude call for the concierge (Anthropic Python SDK). One request per reply: the client's data is fetched
beforehand and passed as FACTS, so no tools or agent loop are needed."""
import os
from typing import Dict, List, Optional

import anthropic

from .prompts import SYSTEM_PROMPT

MODEL = os.environ.get("CONCIERGE_MODEL", "claude-opus-5-5")
EFFORT = os.environ.get("CONCIERGE_EFFORT", "medium")  # low | medium | high

_client: Optional[anthropic.Anthropic] = None


def client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
    return _client


def generate(facts_text: str, history: List[Dict], instruction: str) -> Optional[str]:
    """Return the assistant's text, or None if the model declined or produced no text.

    history: previous turns [{"role": "user"|"assistant", "content": str}], oldest first (already trimmed).
    instruction: the client's new message, or the daily-report instruction.
    """
    messages = list(history) + [{
        "role": "user",
        "content": f"FACTS (source of truth for this client):\n{facts_text}\n\nCLIENT MESSAGE / TASK:\n{instruction}",
    }]
    try:
        response = client().beta.messages.create(
            model=MODEL,
            max_tokens=16000,  # thinking is always on with claude-opus-5-5 and counts toward this limit
            system=[{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
            output_config={"effort": EFFORT},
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

    if response.stop_reason in ("refusal", "max_tokens"):
        return None  # declined, or cut off mid-reply: never send a truncated answer
    text = "".join(b.text for b in response.content if b.type == "text").strip()
    return text or None
