"""EDGAR API client: CIK lookup, submission fetch, XBRL, filing download."""

import time
import requests
from config import SEC_USER_AGENT, XBRL_CONCEPTS

_HEADERS = {"User-Agent": SEC_USER_AGENT, "Accept-Encoding": "gzip, deflate"}
_TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
_SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik}.json"
_COMPANYFACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
_FILING_INDEX_URL = (
    "https://www.sec.gov/Archives/edgar/full-index/archives/"
    "{accession_path}/{accession}-index.json"
)


def _get(url: str, **kwargs) -> requests.Response:
    """GET with SEC-required User-Agent and polite rate limiting."""
    time.sleep(0.11)
    resp = requests.get(url, headers=_HEADERS, timeout=30, **kwargs)
    resp.raise_for_status()
    return resp


# ── CIK lookup ────────────────────────────────────────────────────────────────

def get_cik(ticker: str) -> str:
    """Return zero-padded 10-digit CIK for *ticker* (case-insensitive)."""
    data = _get(_TICKERS_URL).json()
    ticker_upper = ticker.upper()
    for entry in data.values():
        if entry["ticker"].upper() == ticker_upper:
            return str(entry["cik_str"]).zfill(10)
    raise ValueError(f"Ticker '{ticker}' not found in EDGAR company tickers list")


# ── Latest 10-K filing ────────────────────────────────────────────────────────

def get_latest_10k(cik: str) -> dict:
    """
    Return metadata dict for the most recent 10-K filing.

    Keys: accession_number, filing_date, fiscal_year_end, primary_document
    """
    url = _SUBMISSIONS_URL.format(cik=cik)
    data = _get(url).json()

    filings = data.get("filings", {}).get("recent", {})
    forms = filings.get("form", [])
    accessions = filings.get("accessionNumber", [])
    dates = filings.get("filingDate", [])
    fiscal_ends = filings.get("fiscalYearEnd", [])
    primary_docs = filings.get("primaryDocument", [])

    for i, form in enumerate(forms):
        if form == "10-K":
            accession = accessions[i].replace("-", "")
            return {
                "accession_number": accessions[i],
                "filing_date": dates[i],
                "fiscal_year_end": fiscal_ends[i] if i < len(fiscal_ends) else "",
                "primary_document": primary_docs[i] if i < len(primary_docs) else "",
                "cik": cik,
                "accession_clean": accession,
            }

    raise ValueError(f"No 10-K found in recent filings for CIK {cik}")


# ── XBRL / company facts ──────────────────────────────────────────────────────

def _latest_annual_value(facts: dict, concept: str) -> float | None:
    """
    Return the most recent annual (10-K) value for *concept* from us-gaap facts.
    Returns None if the concept is absent.
    """
    us_gaap = facts.get("facts", {}).get("us-gaap", {})
    if concept not in us_gaap:
        return None

    units = us_gaap[concept].get("units", {})
    # Values can be in USD, shares, USD/shares, etc.
    for unit_values in units.values():
        annual = [
            v for v in unit_values
            if v.get("form") in ("10-K", "10-K/A") and v.get("val") is not None
        ]
        if annual:
            # Sort by end date descending, take the most recent
            annual.sort(key=lambda v: v.get("end", ""), reverse=True)
            return annual[0]["val"]
    return None


def get_financials(cik: str) -> dict:
    """
    Return a dict of quantitative financial metrics extracted from XBRL.
    Keys match XBRL_CONCEPTS keys in config.py.
    """
    url = _COMPANYFACTS_URL.format(cik=cik)
    facts = _get(url).json()

    results = {}
    for field, concepts in XBRL_CONCEPTS.items():
        for concept in concepts:
            val = _latest_annual_value(facts, concept)
            if val is not None:
                results[field] = val
                break
        else:
            results[field] = None

    return results


# ── Filing HTML download ──────────────────────────────────────────────────────

def get_filing_html(cik: str, accession_number: str, primary_document: str) -> str:
    """
    Download and return the raw HTML of the 10-K primary document.
    """
    # Build the EDGAR archives URL
    # accessionNumber format: "0000320193-24-000123" → path "000032019324000123"
    accession_path = accession_number.replace("-", "")
    cik_stripped = str(int(cik))  # remove leading zeros for URL
    url = (
        f"https://www.sec.gov/Archives/edgar/full-index/{cik_stripped}/"
        f"{accession_path}/{primary_document}"
    )

    # Fallback: use standard Archives path
    url_alt = (
        f"https://www.sec.gov/Archives/edgar/full-index/archives/"
        f"{accession_path}/{primary_document}"
    )

    try:
        return _get(url).text
    except requests.HTTPError:
        return _get(url_alt).text


def get_filing_html_by_index(cik: str, accession_number: str) -> str:
    """
    Fetch the filing index JSON to find primary document, then download HTML.
    More reliable than guessing the URL.
    """
    accession_clean = accession_number.replace("-", "")
    cik_int = str(int(cik))
    index_url = (
        f"https://www.sec.gov/cgi-bin/browse-edgar?"
        f"action=getcompany&CIK={cik_int}&type=10-K&dateb=&owner=include&count=10"
    )

    # Direct index JSON approach
    index_json_url = (
        f"https://www.sec.gov/Archives/edgar/full-index/"
        f"{cik_int}/{accession_clean}/{accession_number}-index.json"
    )
    try:
        index_data = _get(index_json_url).json()
        for doc in index_data.get("directory", {}).get("item", []):
            name = doc.get("name", "")
            if name.endswith(".htm") or name.endswith(".html"):
                doc_url = (
                    f"https://www.sec.gov/Archives/edgar/full-index/"
                    f"{cik_int}/{accession_clean}/{name}"
                )
                return _get(doc_url).text
    except Exception:
        pass

    # Fallback: use submissions API primary document
    meta = get_latest_10k(cik)
    return get_filing_html(cik, accession_number, meta["primary_document"])
