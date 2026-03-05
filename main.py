"""
Cloud Function entry point (HTTP trigger).

Expected POST body (JSON):
  {
    "record_id": "<airtable_record_id>",
    "ticker":    "<stock_ticker_symbol>"
  }

The function:
1. Validates the payload
2. Resolves CIK from EDGAR
3. Fetches the latest 10-K metadata and XBRL financials
4. Downloads and parses the 10-K HTML
5. Runs Claude qualitative extraction
6. Writes all fields back to the triggering Airtable record
"""

import json
import logging
import traceback

import functions_framework
from flask import Request, jsonify

from src.edgar import get_cik, get_latest_10k, get_financials, get_filing_html_by_index
from src.parser import extract_sections
from src.extractor import extract_qualitative
from src.airtable_client import get_record, update_record, build_airtable_fields
import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@functions_framework.http
def sec_pipeline(request: Request):
    """HTTP Cloud Function entry point."""

    # ── Parse request ─────────────────────────────────────────────────────────
    if request.method != "POST":
        return jsonify({"error": "Only POST is supported"}), 405

    try:
        payload = request.get_json(force=True)
    except Exception:
        return jsonify({"error": "Invalid JSON body"}), 400

    record_id = payload.get("record_id")
    ticker = payload.get("ticker") or payload.get("Ticker")

    if not record_id or not ticker:
        return jsonify({"error": "Missing required fields: record_id, ticker"}), 400

    ticker = ticker.strip().upper()
    logger.info("Starting pipeline for ticker=%s record_id=%s", ticker, record_id)

    # ── Mark record as In Progress ────────────────────────────────────────────
    try:
        update_record(record_id, {config.FIELD_STATUS: "Processing"})
    except Exception as e:
        logger.warning("Could not set status to Processing: %s", e)

    # ── Step 1: Resolve CIK ───────────────────────────────────────────────────
    try:
        cik = get_cik(ticker)
        logger.info("Resolved CIK=%s for %s", cik, ticker)
    except ValueError as e:
        _fail(record_id, f"CIK lookup failed: {e}")
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        _fail(record_id, f"CIK lookup error: {e}")
        return jsonify({"error": str(e)}), 500

    # ── Step 2: Fetch latest 10-K metadata ───────────────────────────────────
    try:
        filing_meta = get_latest_10k(cik)
        logger.info("Found 10-K: %s filed %s", filing_meta["accession_number"], filing_meta["filing_date"])
    except Exception as e:
        _fail(record_id, f"10-K fetch failed: {e}")
        return jsonify({"error": str(e)}), 500

    # ── Step 3: XBRL financials ───────────────────────────────────────────────
    try:
        financials = get_financials(cik)
        logger.info("Financials extracted: %s", {k: v for k, v in financials.items() if v is not None})
    except Exception as e:
        logger.warning("XBRL extraction failed (non-fatal): %s", e)
        financials = {}

    # ── Step 4: Download 10-K HTML ────────────────────────────────────────────
    try:
        html = get_filing_html_by_index(cik, filing_meta["accession_number"])
        logger.info("Downloaded 10-K HTML (%d chars)", len(html))
    except Exception as e:
        _fail(record_id, f"10-K download failed: {e}")
        return jsonify({"error": str(e)}), 500

    # ── Step 5: Parse sections ────────────────────────────────────────────────
    try:
        sections = extract_sections(html)
        for key, val in sections.items():
            logger.info("Section %s: %d chars", key, len(val))
    except Exception as e:
        _fail(record_id, f"HTML parsing failed: {e}")
        return jsonify({"error": str(e)}), 500

    # ── Step 6: Claude qualitative extraction ─────────────────────────────────
    try:
        qualitative = extract_qualitative(sections)
        logger.info("Qualitative fields extracted: %s", list(qualitative.keys()))
    except Exception as e:
        logger.warning("Qualitative extraction failed (non-fatal): %s\n%s", e, traceback.format_exc())
        qualitative = {}

    # ── Step 7: Build and write Airtable fields ───────────────────────────────
    try:
        fields = build_airtable_fields(financials, qualitative, filing_meta, status="Complete")
        update_record(record_id, fields)
        logger.info("Airtable record %s updated successfully", record_id)
    except Exception as e:
        _fail(record_id, f"Airtable update failed: {e}")
        return jsonify({"error": str(e)}), 500

    return jsonify({
        "status": "ok",
        "ticker": ticker,
        "cik": cik,
        "filing_date": filing_meta.get("filing_date"),
        "fields_written": list(fields.keys()),
    }), 200


def _fail(record_id: str, message: str):
    """Update Airtable record with error status (best-effort)."""
    logger.error(message)
    try:
        update_record(record_id, {config.FIELD_STATUS: f"Error: {message[:200]}"})
    except Exception:
        pass
