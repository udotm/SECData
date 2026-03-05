## Steps to set up
1. Copy .env.example → .env and fill in your credentials
2. Create Airtable fields matching the names in config.py (Revenue, Net Income, etc.)
3. Local test:
    pip install -r requirements.txt
    functions-framework --target=sec_pipeline --port=8080
    curl -X POST http://localhost:8080 -H "Content-Type: application/json" \
    -d '{"record_id": "recXXX", "ticker": "AAPL"}'
4. Deploy using the gcloud functions deploy command in CLAUDE.md
5. Set up Airtable automation to POST {record_id, ticker} to your function URL on record creation

### SEC user agent

The SEC requires a User-Agent header on every request to data.sec.gov identifying who you are. If you don't include it, they may block your IP.                                                                                   
  Format: "FirstName LastName email@example.com"                                                                                                                                                                                    
  Example: "John Smith john@gmail.com"                                                                                                                                                                                                                                                                                                                                                                                                                            
  That's it — just set it in your .env:

  SEC_USER_AGENT=John Smith john@gmail.com

  It's not a key or token, just your name and email so the SEC can contact you if your script misbehaves. The data itself is completely free and public.