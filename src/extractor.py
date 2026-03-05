"""Claude API: qualitative extraction from 10-K sections."""

import json
import re
import anthropic
from config import ANTHROPIC_API_KEY, CLAUDE_MODEL

_client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

_SYSTEM_PROMPT = (
    "You are a financial analyst extracting structured information from SEC 10-K filings. "
    "Return ONLY valid JSON matching the schema requested. Do not add markdown fences or commentary."
)


def _call_claude(prompt: str) -> dict:
    """Send *prompt* to Claude and parse the JSON response."""
    message = _client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=2048,
        system=_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = message.content[0].text.strip()
    # Strip markdown fences if the model adds them despite instructions
    if raw.startswith("```"):
        raw = re.sub(r"```[a-z]*\n?", "", raw).strip().rstrip("```").strip()
    return json.loads(raw)


# ── Per-section extraction functions ─────────────────────────────────────────

def extract_item1(text: str) -> dict:
    """Extract business summary, key products/segments, competitive positioning."""
    prompt = f"""Analyze the following SEC 10-K Item 1 (Business) section and return a JSON object with exactly these keys:

{{
  "business_summary": "<2-3 sentence overview of what the company does>",
  "key_products_segments": "<comma-separated list of main products, services, or business segments>",
  "competitive_positioning": "<1-2 sentences on how the company describes its competitive advantages>"
}}

Item 1 text:
{text}"""
    return _call_claude(prompt)


def extract_item1a(text: str) -> dict:
    """Extract primary risk factors and notable red flags."""
    prompt = f"""Analyze the following SEC 10-K Item 1A (Risk Factors) section and return a JSON object with exactly these keys:

{{
  "primary_risk_factors": "<3-5 most significant risks, each on its own line starting with '- '>",
  "notable_red_flags": "<any unusually severe or distinctive risks worth flagging; empty string if none>"
}}

Item 1A text:
{text}"""
    return _call_claude(prompt)


def extract_item7(text: str) -> dict:
    """Extract MD&A highlights, management tone, and forward-looking guidance."""
    prompt = f"""Analyze the following SEC 10-K Item 7 (MD&A) section and return a JSON object with exactly these keys:

{{
  "mdna_highlights": "<3-5 key financial or operational highlights management discusses, each on its own line starting with '- '>",
  "management_tone": "<one of: Optimistic, Cautious, Neutral, Defensive — with a 1-sentence justification>",
  "guidance": "<any forward-looking statements, targets, or outlook management provides; empty string if none>"
}}

Item 7 text:
{text}"""
    return _call_claude(prompt)


# ── Main extraction entry point ───────────────────────────────────────────────

def extract_qualitative(sections: dict[str, str]) -> dict:
    """
    Run Claude extraction on all three sections.
    Returns a flat dict of qualitative fields ready to write to Airtable.
    """
    results = {}

    if sections.get("item1"):
        try:
            data = extract_item1(sections["item1"])
            results["business_summary"] = data.get("business_summary", "")
            results["key_products"] = data.get("key_products_segments", "")
            results["competitive_positioning"] = data.get("competitive_positioning", "")
        except Exception as e:
            results["business_summary"] = f"[Extraction error: {e}]"
            results["key_products"] = ""
            results["competitive_positioning"] = ""

    if sections.get("item1a"):
        try:
            data = extract_item1a(sections["item1a"])
            results["primary_risks"] = data.get("primary_risk_factors", "")
            results["red_flags"] = data.get("notable_red_flags", "")
        except Exception as e:
            results["primary_risks"] = f"[Extraction error: {e}]"
            results["red_flags"] = ""

    if sections.get("item7"):
        try:
            data = extract_item7(sections["item7"])
            results["mdna_highlights"] = data.get("mdna_highlights", "")
            results["management_tone"] = data.get("management_tone", "")
            results["guidance"] = data.get("guidance", "")
        except Exception as e:
            results["mdna_highlights"] = f"[Extraction error: {e}]"
            results["management_tone"] = ""
            results["guidance"] = ""

    return results
