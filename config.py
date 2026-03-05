"""Configuration: env var loading and field name mappings."""

import os
from dotenv import load_dotenv

load_dotenv()

# ── Secrets ──────────────────────────────────────────────────────────────────
ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]
AIRTABLE_API_KEY = os.environ["AIRTABLE_API_KEY"]
AIRTABLE_BASE_ID = os.environ["AIRTABLE_BASE_ID"]
AIRTABLE_TABLE_NAME = os.environ.get("AIRTABLE_TABLE_NAME", "Companies")
SEC_USER_AGENT = os.environ.get("SEC_USER_AGENT", "SECData contact@example.com")

# ── Airtable field names ──────────────────────────────────────────────────────
# Quantitative (XBRL-sourced)
FIELD_REVENUE = "Revenue"
FIELD_NET_INCOME = "Net Income"
FIELD_EPS_DILUTED = "EPS (Diluted)"
FIELD_TOTAL_ASSETS = "Total Assets"
FIELD_TOTAL_DEBT = "Total Debt"
FIELD_OPERATING_CASH_FLOW = "Operating Cash Flow"
FIELD_GROSS_PROFIT = "Gross Profit"
FIELD_SHARES_OUTSTANDING = "Shares Outstanding"
FIELD_FISCAL_YEAR_END = "Fiscal Year End"
FIELD_FILING_DATE = "Filing Date"
FIELD_ACCESSION_NUMBER = "Accession Number"

# Qualitative (Claude-sourced)
FIELD_BUSINESS_SUMMARY = "Business Summary"
FIELD_KEY_PRODUCTS = "Key Products/Segments"
FIELD_PRIMARY_RISKS = "Primary Risk Factors"
FIELD_MDNA_HIGHLIGHTS = "MD&A Highlights"
FIELD_MANAGEMENT_TONE = "Management Tone"
FIELD_COMPETITIVE_POSITIONING = "Competitive Positioning"
FIELD_GUIDANCE = "Forward-Looking Guidance"
FIELD_RED_FLAGS = "Notable Red Flags"

# Status
FIELD_STATUS = "Pipeline Status"
FIELD_TICKER = "Ticker"

# ── XBRL concept priority lists ───────────────────────────────────────────────
XBRL_CONCEPTS = {
    "revenue": [
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "Revenues",
        "SalesRevenueNet",
        "SalesRevenueGoodsNet",
    ],
    "net_income": ["NetIncomeLoss"],
    "eps_diluted": ["EarningsPerShareDiluted"],
    "total_assets": ["Assets"],
    "total_debt": ["LongTermDebtNoncurrent", "LongTermDebt"],
    "operating_cash_flow": ["NetCashProvidedByUsedInOperatingActivities"],
    "gross_profit": ["GrossProfit"],
    "shares_outstanding": [
        "CommonStockSharesOutstanding",
        "CommonStockSharesIssued",
    ],
}

# ── Claude model ──────────────────────────────────────────────────────────────
CLAUDE_MODEL = "claude-sonnet-4-6"
MAX_SECTION_CHARS = 60_000  # ~15k tokens; truncate sections beyond this
