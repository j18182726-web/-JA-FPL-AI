# JA FPL AI — Abujbran FC

Stage 1: account data connection and squad snapshot.

## Account configuration
- Team: Abujbran FC
- Manager: Abujbran Al-Hawthari
- Entry ID: 10648566
- Default gameweek: GW17

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy
Push these files to a GitHub repository, then deploy `app.py` from Streamlit Community Cloud.

## Scope and safety
- Uses public, read-only FPL endpoints.
- Does not ask for an FPL password, session cookie, or other login credentials.
- Does not make transfers, change captaincy, or activate chips.
- FPL's public endpoints are not a formally guaranteed developer API and may change.
- GW17 is the default selected gameweek; choose another gameweek from the dropdown when needed.
