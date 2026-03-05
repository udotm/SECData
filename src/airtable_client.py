"""Airtable read/write using pyairtable."""

from pyairtable import Api
import config

_api = Api(config.AIRTABLE_API_KEY)
_table = _api.table(config.AIRTABLE_BASE_ID, config.AIRTABLE_TABLE_NAME)


def get_record(record_id: str) -> dict:
    """Fetch a single Airtable record by ID. Returns the fields dict."""
    record = _table.get(record_id)
    return record.get("fields", {})


def update_record(record_id: str, fields: dict) -> dict:
    """
    PATCH an existing Airtable record with *fields*.
    Only provided fields are updated; others are left untouched.
    Returns the updated record.
    """
    return _table.update(record_id, fields)


def build_airtable_fields(
    financials: dict,
    qualitative: dict,
    filing_meta: dict,
    status: str = "Complete",
) -> dict:
    """
    Map internal field names → Airtable field names defined in config.py.
    Returns a dict suitable for passing to update_record().
    """
    f = {}

    # ── Quantitative ──────────────────────────────────────────────────────────
    def _set(airtable_field: str, value):
        if value is not None:
            f[airtable_field] = value

    _set(config.FIELD_REVENUE, financials.get("revenue"))
    _set(config.FIELD_NET_INCOME, financials.get("net_income"))
    _set(config.FIELD_EPS_DILUTED, financials.get("eps_diluted"))
    _set(config.FIELD_TOTAL_ASSETS, financials.get("total_assets"))
    _set(config.FIELD_TOTAL_DEBT, financials.get("total_debt"))
    _set(config.FIELD_OPERATING_CASH_FLOW, financials.get("operating_cash_flow"))
    _set(config.FIELD_GROSS_PROFIT, financials.get("gross_profit"))
    _set(config.FIELD_SHARES_OUTSTANDING, financials.get("shares_outstanding"))

    # ── Filing metadata ───────────────────────────────────────────────────────
    _set(config.FIELD_FISCAL_YEAR_END, filing_meta.get("fiscal_year_end"))
    _set(config.FIELD_FILING_DATE, filing_meta.get("filing_date"))
    _set(config.FIELD_ACCESSION_NUMBER, filing_meta.get("accession_number"))

    # ── Qualitative ───────────────────────────────────────────────────────────
    _set(config.FIELD_BUSINESS_SUMMARY, qualitative.get("business_summary"))
    _set(config.FIELD_KEY_PRODUCTS, qualitative.get("key_products"))
    _set(config.FIELD_PRIMARY_RISKS, qualitative.get("primary_risks"))
    _set(config.FIELD_MDNA_HIGHLIGHTS, qualitative.get("mdna_highlights"))
    _set(config.FIELD_MANAGEMENT_TONE, qualitative.get("management_tone"))
    _set(config.FIELD_COMPETITIVE_POSITIONING, qualitative.get("competitive_positioning"))
    _set(config.FIELD_GUIDANCE, qualitative.get("guidance"))
    _set(config.FIELD_RED_FLAGS, qualitative.get("red_flags"))

    # ── Status ────────────────────────────────────────────────────────────────
    f[config.FIELD_STATUS] = status

    return f
