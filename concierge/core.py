"""Pure logic for the client concierge (no network, no third-party packages; unit tested).

- Phone normalization and client identification
- Daily facts: the ONLY numbers the assistant may quote, computed deterministically from synced platform data
- Reply guardrails: block invented numbers, alarming language, internal jargon, other clients' names, PII
- Handoff tag parsing and simple commands (STOP / START / REPORT)
"""
import re
from datetime import date, timedelta
from typing import Dict, Iterable, List, Optional, Tuple

PLATFORM_NAMES = {"google": "Google Ads", "meta": "Meta Ads (Facebook & Instagram)", "tiktok": "TikTok Ads"}

# Words the assistant must never use with clients (alarming / panic tone).
ALARM_WORDS = (
    "urgent", "urgently", "alarming", "alarm", "crisis", "emergency", "critical", "panic", "disaster",
    "catastrophic", "terrible", "horrible", "worried", "worrying", "worrisome", "dangerous", "failing",
    "failure", "broken", "collapse", "collapsed", "plummet", "plummeted", "crash", "crashed", "red flag",
)
# Internal vocabulary that must not leak to clients.
INTERNAL_PATTERNS = (
    r"\bAL-\d{2}\b", r"\bP[1-4]\b", r"\bN[0-3]\b", r"\bA\d{1,2}\b(?!\w)", r"\bsubagent", r"\borchestrator\b",
    r"\bn8n\b", r"\bsupabase\b", r"\bevolution api\b", r"\bdedupe_key\b", r"\baction[_ ]log\b",
    r"\bqa[- ]guardian\b", r"\bsystem prompt\b",
)
PROMISE_PATTERNS = (r"\bguarantee", r"\bwe promise\b", r"\b100% sure\b", r"\brisk[- ]free\b")
HANDOFF_RE = re.compile(r"\[\[HANDOFF:\s*(.+?)\]\]", re.IGNORECASE | re.DOTALL)
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?\d[\d\s().-]{8,}\d)(?!\d)")
# Numbers in prose. Money: "$1,234", "$ 1,234", "1,234 USD", "1,234 dollars". Percent: "12%", "12 percent", "12 pct".
NUMBER_RE = re.compile(
    r"(?<![\w.])(\$\s?)?(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?\s?(%|percent\b|pct\b|usd\b|dollars?\b|bucks\b)?",
    re.IGNORECASE)
MONEY_UNITS = ("usd", "dollar", "dollars", "bucks")
PCT_UNITS = ("%", "percent", "pct")
UP_WORDS = re.compile(r"(\bup\b|\bincreas\w*|\brose\b|\brise\b|\bgrew\b|\bgrowth\b|\bhigher\b|\bmore\b|▲|\+)\s*[\w\s,$]{0,12}$", re.IGNORECASE)
DOWN_WORDS = re.compile(r"(\bdown\b|\bdecreas\w*|\bdropp?\w*|\bfell\b|\bfall\w*|\blower\b|\bless\b|▼)\s*[\w\s,$]{0,12}$", re.IGNORECASE)
# Facts keys whose numbers are not quotable figures (dates, labels).
NON_FIGURE_KEYS = ("report_date", "report_weekday", "data_note", "client_name")
MIN_CLIENT_NAME_LEN = 3


# ------------------------------------------------------------------ identification

def normalize_phone(raw: str, default_country: str = "1") -> str:
    """Return digits-only E.164 without '+', e.g. '+1 (713) 555-0100' -> '17135550100'.

    Accepts WhatsApp JIDs ('17135550100@s.whatsapp.net'). A 10-digit number gets the default country code.
    """
    raw = (raw or "").split("@")[0]
    digits = re.sub(r"\D", "", raw)
    if len(digits) == 10:
        digits = default_country + digits
    if not 8 <= len(digits) <= 15:
        raise ValueError("not a valid phone number")
    return digits


def identify(phone: str, contacts: Iterable[Dict]) -> Tuple[str, List[Dict]]:
    """Match a sender against active client contacts.

    Returns (status, matches): 'unknown' (no match), 'single', or 'multiple' (one person linked to several clients,
    e.g. an owner of two businesses: the assistant may discuss all of THEIR clients, never anyone else's).
    """
    try:
        p = normalize_phone(phone)
    except ValueError:  # groups, broadcast lists, @lid ids, garbage
        return "unknown", []
    matches = []
    for c in contacts:
        if not c.get("active", True):
            continue
        try:
            if normalize_phone(c.get("phone") or "") == p:
                matches.append(c)
        except ValueError:  # one badly stored contact must not break everyone else
            continue
    if not matches:
        return "unknown", []
    return ("single" if len(matches) == 1 else "multiple"), matches


def safe_phone(raw: str) -> Optional[str]:
    try:
        return normalize_phone(raw)
    except ValueError:
        return None


def mask_pii(text: str) -> str:
    """Replace emails and phone numbers (e.g. in a handoff reason) so alerts never carry PII."""
    return PHONE_RE.sub("[phone]", EMAIL_RE.sub("[email]", text or ""))


def parse_command(text: str) -> Optional[str]:
    t = (text or "").strip().upper()
    if t in ("STOP", "UNSUBSCRIBE", "CANCEL REPORTS"):
        return "STOP"
    if t in ("START", "SUBSCRIBE"):
        return "START"
    if t in ("REPORT", "DAILY REPORT", "YESTERDAY"):
        return "REPORT"
    return None


# ------------------------------------------------------------------ facts

def _sum(rows: List[Dict], key: str) -> float:
    return float(sum(float(r.get(key) or 0) for r in rows))


def _kpis(rows: List[Dict]) -> Dict:
    spend, impr, clicks = _sum(rows, "spend_usd"), _sum(rows, "impressions"), _sum(rows, "clicks")
    conv, value = _sum(rows, "conversions"), _sum(rows, "conv_value_usd")
    return {
        "spend": round(spend, 2),
        "impressions": int(impr),
        "clicks": int(clicks),
        "ctr_pct": round(clicks / impr * 100, 2) if impr else None,
        "conversions": round(conv, 1),
        "cost_per_conversion": round(spend / conv, 2) if conv else None,
        "conversion_value": round(value, 2) if value else None,
        "roas": round(value / spend, 2) if spend and value else None,
    }


def _change(cur: Optional[float], prev: Optional[float]) -> Optional[float]:
    if cur is None or prev in (None, 0):
        return None
    return round((cur / prev - 1) * 100, 1)


def build_daily_facts(client: Dict, report_date: date, rows: List[Dict], plan_usd: Optional[float],
                      actions: List[Dict], targets: Optional[Dict] = None) -> Dict:
    """Facts for one client and day. `rows` = daily_metrics for the month up to and including report_date.

    Only these facts may be quoted to the client. `actions` = the client's action_log entries for report_date
    (already written in plain English).
    """
    targets = targets or {}
    prev_date = report_date - timedelta(days=1)
    day = [r for r in rows if str(r["date"]) == report_date.isoformat() and r["platform"] in PLATFORM_NAMES]
    prev = [r for r in rows if str(r["date"]) == prev_date.isoformat() and r["platform"] in PLATFORM_NAMES]
    mtd = [r for r in rows if str(r["date"])[:7] == report_date.isoformat()[:7]
           and str(r["date"]) <= report_date.isoformat() and r["platform"] in PLATFORM_NAMES]

    total, total_prev = _kpis(day), _kpis(prev)
    platforms = {}
    for key, name in PLATFORM_NAMES.items():
        prow = [r for r in day if r["platform"] == key]
        if prow:
            platforms[name] = _kpis(prow)

    mtd_k = _kpis(mtd)
    days_in_month = (date(report_date.year + report_date.month // 12, report_date.month % 12 + 1, 1) - timedelta(days=1)).day
    pace = None
    if plan_usd:
        expected = plan_usd * report_date.day / days_in_month
        pace = {"plan": round(plan_usd, 2), "expected_by_now": round(expected, 2),
                "pace_pct": round(mtd_k["spend"] / expected * 100, 1) if expected else None}

    team = [a["action"] for a in actions if a.get("action")]
    return {
        "client_name": client["name"],
        "report_date": report_date.isoformat(),
        "report_weekday": report_date.strftime("%A"),
        "yesterday_total": total,
        "change_vs_previous_day_pct": {
            "spend": _change(total["spend"], total_prev["spend"]),
            "conversions": _change(total["conversions"], total_prev["conversions"]),
            "clicks": _change(total["clicks"], total_prev["clicks"]),
        },
        "by_platform": platforms,
        "month_to_date": {**mtd_k, "pacing": pace},
        "targets": {k: v for k, v in targets.items() if v},
        "team_activity_yesterday": team,
        "team_reviewed_account": bool(team),
        "data_note": "Platform-reported numbers; conversions can be updated by the platforms for a few days.",
    }


def facts_to_text(facts: Dict) -> str:
    """Compact, deterministic rendering used inside the model prompt."""
    import json
    return json.dumps(facts, indent=1, sort_keys=True, default=str)


# ------------------------------------------------------------------ guardrails

def allowed_numbers(facts: Dict) -> List[float]:
    """Every figure the reply may quote, signs preserved. Dates and labels are excluded."""
    out: List[float] = []

    def walk(x, key=None):
        if key in NON_FIGURE_KEYS or isinstance(x, bool):
            return
        if isinstance(x, (int, float)):
            out.append(float(x))
        elif isinstance(x, dict):
            for k, v in x.items():
                walk(v, k)
        elif isinstance(x, list):
            for v in x:
                walk(v)
        elif isinstance(x, str):
            for m in NUMBER_RE.finditer(x):
                out.append(float((m.group(2) + (m.group(3) or "")).replace(",", "")))
    walk(facts)
    return out


def _close(cand: float, value: float, is_pct: bool) -> bool:
    if abs(cand - value) <= max(0.5 if is_pct else 0.01, abs(cand) * 0.005):
        return True
    # money rounded to whole dollars in prose ($1,234.56 -> $1,235)
    return (not is_pct) and abs(round(cand) - value) < 1e-9


def _matches(value: float, allowed: List[float], is_pct: bool, direction: Optional[str] = None) -> bool:
    """`value` is written without sign. A change written as 'up'/'down' must match the sign of a fact."""
    for a in allowed:
        if not _close(abs(a), value, is_pct):
            continue
        if direction == "up" and a < 0:
            continue
        if direction == "down" and a > 0 and is_pct:
            # a positive non-change % (CTR 2.4%) can't be described as a drop of 2.4%
            continue
        return True
    return False


def check_reply(reply: str, facts: Optional[Dict], other_client_names: Iterable[str] = (),
                allow_extra_numbers: Iterable[float] = ()) -> List[str]:
    """Return a list of problems; empty list means the reply may be sent."""
    problems = []
    low = reply.lower()
    for w in ALARM_WORDS:
        if re.search(r"\b" + re.escape(w) + r"\b", low):
            problems.append(f"alarming word: {w}")
    for pat in INTERNAL_PATTERNS:
        if re.search(pat, reply, re.IGNORECASE):
            problems.append(f"internal jargon: {pat}")
    for pat in PROMISE_PATTERNS:
        if re.search(pat, low):
            problems.append("promise/guarantee language")
    if EMAIL_RE.search(reply):
        problems.append("contains an email address")
    if PHONE_RE.search(reply):
        problems.append("contains a phone number")
    for name in other_client_names:
        name = (name or "").strip()
        if len(name) < MIN_CLIENT_NAME_LEN:
            continue
        if re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", reply, re.IGNORECASE):
            problems.append(f"mentions another client: {name}")
    if facts is not None:
        allowed = allowed_numbers(facts) + [float(x) for x in allow_extra_numbers]
        for m in NUMBER_RE.finditer(reply):
            unit = (m.group(4) or "").lower()
            is_money = bool(m.group(1)) or unit in MONEY_UNITS
            is_pct = unit in PCT_UNITS
            if not (is_money or is_pct):
                continue  # plain counts like "3 changes" are fine; money and % must come from the facts
            value = float((m.group(2) + (m.group(3) or "")).replace(",", ""))
            before = reply[max(0, m.start() - 30):m.start()]
            direction = "up" if UP_WORDS.search(before) else "down" if DOWN_WORDS.search(before) else None
            if not _matches(value, allowed, is_pct, direction if is_pct else None):
                problems.append(f"number not in the facts: {m.group(0).strip()}")
    if len(reply) > 1500:
        problems.append("too long for WhatsApp (max 1500 characters)")
    return problems


def split_handoff(reply: str) -> Tuple[str, Optional[str]]:
    """Remove a [[HANDOFF: reason]] tag (the model's request to involve the account manager)."""
    m = HANDOFF_RE.search(reply)
    if not m:
        return reply.strip(), None
    return HANDOFF_RE.sub("", reply).strip(), m.group(1).strip()


# ------------------------------------------------------------------ safe fallback messages (no model involved)

def fallback_report(facts: Dict) -> str:
    """Plain, positive, fully deterministic daily report used when the model output fails the guardrails."""
    t = facts["yesterday_total"]
    lines = [f"Good morning! Here's your {facts['report_weekday']} recap for {facts['client_name']} 📊", ""]
    lines.append(f"• Investment: ${t['spend']:,.2f}")
    lines.append(f"• Clicks: {t['clicks']:,}" + (f" (CTR {t['ctr_pct']}%)" if t["ctr_pct"] is not None else ""))
    lines.append(f"• Conversions: {t['conversions']:g}")
    if t["cost_per_conversion"] is not None:
        lines.append(f"• Cost per conversion: ${t['cost_per_conversion']:,.2f}")
    if t["roas"] is not None:
        lines.append(f"• ROAS: {t['roas']}x")
    lines.append("")
    if facts["team_activity_yesterday"]:
        lines.append("Our team was active in your account yesterday:")
        lines += [f"• {a}" for a in facts["team_activity_yesterday"][:4]]
    else:
        lines.append("Our team keeps reviewing and fine-tuning your campaigns every day.")
    lines += ["", "Any questions? Just reply here. 🙂"]
    return "\n".join(lines)


UNKNOWN_NUMBER_REPLY = ("Hi! This is the Astoundz client assistant. I couldn't match this number to an account yet. "
                        "Your account manager will reach out shortly to help. 🙂")
OPTED_OUT_REPLY = "You're unsubscribed from daily reports. Reply START anytime to turn them back on."
OPTED_IN_REPLY = "You're all set! You'll receive your daily account recap every morning. 🙂"
ERROR_REPLY = ("Thanks for your message! I'm pulling the latest numbers. Your account manager will follow up "
               "shortly if I can't answer right away. 🙂")
