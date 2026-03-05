"""HTML/text parsing: extract Item 1, 1A, 7 sections from 10-K filings."""

import re
from bs4 import BeautifulSoup
from config import MAX_SECTION_CHARS

# Regex patterns to locate section boundaries in normalized text.
# 10-K items can be styled as "Item 1.", "ITEM 1.", "Item 1 ", etc.
_ITEM_PATTERNS = {
    "item1": re.compile(
        r"item\s*1[\.\s]+business\b",
        re.IGNORECASE,
    ),
    "item1a": re.compile(
        r"item\s*1a[\.\s]+risk\s*factors?\b",
        re.IGNORECASE,
    ),
    "item1b": re.compile(
        r"item\s*1b[\.\s]+",
        re.IGNORECASE,
    ),
    "item7": re.compile(
        r"item\s*7[\.\s]+management.s\s+discussion\b",
        re.IGNORECASE,
    ),
    "item7a": re.compile(
        r"item\s*7a[\.\s]+quantitative",
        re.IGNORECASE,
    ),
    "item8": re.compile(
        r"item\s*8[\.\s]+financial\s+statements?\b",
        re.IGNORECASE,
    ),
}


def _html_to_text(html: str) -> str:
    """Strip HTML tags and return normalized plain text."""
    soup = BeautifulSoup(html, "lxml")
    # Remove script/style elements
    for tag in soup(["script", "style", "head"]):
        tag.decompose()
    text = soup.get_text(separator="\n")
    # Collapse excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def _find_section(text: str, start_pattern: re.Pattern, end_patterns: list[re.Pattern]) -> str:
    """
    Extract text between *start_pattern* and the first matching *end_pattern*.
    Returns empty string if start is not found.
    """
    start_match = start_pattern.search(text)
    if not start_match:
        return ""

    start_pos = start_match.start()
    end_pos = len(text)

    for end_pat in end_patterns:
        end_match = end_pat.search(text, start_match.end())
        if end_match and end_match.start() < end_pos:
            end_pos = end_match.start()

    return text[start_pos:end_pos].strip()


def extract_sections(html: str) -> dict[str, str]:
    """
    Parse 10-K HTML and return a dict with keys:
      - item1:  Business
      - item1a: Risk Factors
      - item7:  MD&A

    Each value is plain text, truncated to MAX_SECTION_CHARS.
    """
    text = _html_to_text(html)

    sections = {}

    # Item 1: Business — ends at Item 1A or Item 2
    sections["item1"] = _find_section(
        text,
        _ITEM_PATTERNS["item1"],
        [
            _ITEM_PATTERNS["item1a"],
            re.compile(r"item\s*2[\.\s]+", re.IGNORECASE),
        ],
    )

    # Item 1A: Risk Factors — ends at Item 1B or Item 2
    sections["item1a"] = _find_section(
        text,
        _ITEM_PATTERNS["item1a"],
        [
            _ITEM_PATTERNS["item1b"],
            re.compile(r"item\s*2[\.\s]+", re.IGNORECASE),
        ],
    )

    # Item 7: MD&A — ends at Item 7A or Item 8
    sections["item7"] = _find_section(
        text,
        _ITEM_PATTERNS["item7"],
        [
            _ITEM_PATTERNS["item7a"],
            _ITEM_PATTERNS["item8"],
        ],
    )

    # Truncate each section to stay within Claude's practical context
    for key in sections:
        if len(sections[key]) > MAX_SECTION_CHARS:
            sections[key] = sections[key][:MAX_SECTION_CHARS] + "\n\n[... truncated ...]"

    return sections
