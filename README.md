# Investor Finder (Streamlit)

## What it does
- Loads your investor database from:
  - a Google Sheets **CSV export URL**, or
  - an uploaded local CSV
- Filters rows where your typed phrase appears **anywhere** in a chosen column (case-insensitive, literal substring)
- Optional **stage tag** filter that treats stage as multi-value tags (splits on commas/semicolons/slashes/pipes)

## Setup
```bash
python3 -m pip install -r requirements.txt
```

## Run
```bash
python3 -m streamlit run app.py
```

## Google Sheets CSV export URL format
```
https://docs.google.com/spreadsheets/d/SPREADSHEET_ID/export?format=csv&gid=GID
```

## Notes on CSV errors
If your Google export contains malformed rows (usually caused by weird embedded newlines/quotes),
the app reads with pandas `engine="python"` and `on_bad_lines="skip"` so it keeps running.
