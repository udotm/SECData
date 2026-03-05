# EDGAR 10-K → Airtable Pipeline

## Architecture

```
Airtable (new record) → webhook → Cloud Function (Python)
                                        ↓
                              EDGAR XBRL API (financials)
                              EDGAR filing HTML (10-K text)
                                        ↓
                              Claude API (qualitative extraction)
                                        ↓
                              Airtable PATCH (update record)
```

## Project Structure

```
SECData/
├── main.py                  # Cloud Function entry point (HTTP trigger)
├── src/
│   ├── edgar.py             # EDGAR API client (CIK lookup, XBRL, filing download)
│   ├── extractor.py         # Claude API: qualitative extraction
│   ├── parser.py            # BeautifulSoup: extract Item 1, 1A, 7 sections
│   └── airtable_client.py   # pyairtable read/write wrapper
├── config.py                # Field mappings, constants, env var loading
├── requirements.txt
├── .env.example
├── .gcloudignore
└── CLAUDE.md
```

## Environment Variables

| Variable | Description |
|---|---|
| `ANTHROPIC_API_KEY` | Claude API key |
| `AIRTABLE_API_KEY` | Airtable personal access token |
| `AIRTABLE_BASE_ID` | e.g. `appXXXXXXXXXXXX` |
| `AIRTABLE_TABLE_NAME` | Table name (default: `Companies`) |
| `SEC_USER_AGENT` | Required by SEC: `"Your Name email@example.com"` |

## Airtable Schema

### Quantitative fields (number type)
- Revenue, Net Income, EPS (Diluted), Total Assets, Total Debt
- Operating Cash Flow, Gross Profit, Shares Outstanding

### Date fields
- Fiscal Year End, Filing Date

### Text fields
- Accession Number, Business Summary, Key Products/Segments
- Primary Risk Factors, MD&A Highlights, Management Tone
- Competitive Positioning, Forward-Looking Guidance, Notable Red Flags

### Single-line text
- Ticker, Pipeline Status

## Webhook Payload

Airtable automation should POST:
```json
{
  "record_id": "recXXXXXXXXXXXXXX",
  "ticker": "AAPL"
}
```

## Deployment

```bash
# Set up secrets in Google Cloud Secret Manager first
gcloud secrets create ANTHROPIC_API_KEY --data-file=- <<< "your-key"
gcloud secrets create AIRTABLE_API_KEY --data-file=- <<< "your-key"
gcloud secrets create AIRTABLE_BASE_ID --data-file=- <<< "appXXX"
gcloud secrets create AIRTABLE_TABLE_NAME --data-file=- <<< "Companies"
gcloud secrets create SEC_USER_AGENT --data-file=- <<< "Name email@example.com"

# Deploy
gcloud functions deploy sec-10k-pipeline \
  --runtime python311 \
  --trigger-http \
  --allow-unauthenticated \
  --region us-central1 \
  --entry-point sec_pipeline \
  --memory 512MB \
  --timeout 540s \
  --set-secrets \
    "ANTHROPIC_API_KEY=ANTHROPIC_API_KEY:latest,\
AIRTABLE_API_KEY=AIRTABLE_API_KEY:latest,\
AIRTABLE_BASE_ID=AIRTABLE_BASE_ID:latest,\
AIRTABLE_TABLE_NAME=AIRTABLE_TABLE_NAME:latest,\
SEC_USER_AGENT=SEC_USER_AGENT:latest"
```

## Local Testing

```bash
# Install dependencies
pip install -r requirements.txt

# Copy and fill in secrets
cp .env.example .env

# Run local functions-framework server
functions-framework --target=sec_pipeline --port=8080

# In another terminal, send a test request
curl -X POST http://localhost:8080 \
  -H "Content-Type: application/json" \
  -d '{"record_id": "recXXXXXXXXXXXXXX", "ticker": "AAPL"}'
```

## Key Implementation Notes

- **SEC rate limiting**: 0.11s sleep between every EDGAR request; `User-Agent` header required
- **10-K sections**: Parsed with regex + BeautifulSoup; each section truncated to ~15k tokens
- **Claude model**: `claude-sonnet-4-6`; returns structured JSON per section
- **Airtable PATCH**: Updates only the triggering record — no duplicate risk
- **Error handling**: Failures write `"Error: ..."` to Pipeline Status field; XBRL/qualitative failures are non-fatal
- **Cloud Function timeout**: Set to 540s (9 min) — large 10-Ks + Claude calls can take 2-3 min
