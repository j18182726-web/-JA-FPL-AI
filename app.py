import requests
import streamlit as st
import pandas as pd
from datetime import datetime
from zoneinfo import ZoneInfo

ENTRY_ID = 10648566
TEAM_NAME = "Abujbran FC"
MANAGER_NAME = "Abujbran Al-Hawthari"
DEFAULT_EVENT = 17
API = "https://fantasy.premierleague.com/api/"
HEADERS = {"User-Agent": "Mozilla/5.0 JA-FPL-AI/1.0", "Accept": "application/json"}

st.set_page_config(page_title="JA FPL AI | Abujbran FC", page_icon="⚽", layout="wide")

st.markdown("""
<style>
.main {background: #0b1220;}
.block-container {padding-top: 1.6rem;}
[data-testid="stMetric"] {background:#121e31;padding:14px;border:1px solid #26364d;border-radius:12px;}
</style>
""", unsafe_allow_html=True)

st.title("⚽ JA FPL AI")
st.caption("Autonomous Fantasy Premier League Analyst · Stage 1: Data Connection")
st.markdown(f"### {TEAM_NAME}  \n**Manager:** {MANAGER_NAME}　·　**Entry ID:** `{ENTRY_ID}`")

@st.cache_data(ttl=300, show_spinner=False)
def api_get(path):
    response = requests.get(API + path.lstrip("/"), headers=HEADERS, timeout=25)
    response.raise_for_status()
    return response.json()

def money(value):
    return "—" if value is None else f"£{value / 10:.1f}m"

def num(value):
    return "—" if value is None else f"{value:,}"

try:
    with st.spinner("Connecting to the official FPL public data endpoints..."):
        bootstrap = api_get("bootstrap-static/")
        entry = api_get(f"entry/{ENTRY_ID}/")

    events = bootstrap.get("events", [])
    players = {p["id"]: p for p in bootstrap.get("elements", [])}
    teams = {t["id"]: t["name"] for t in bootstrap.get("teams", [])}
    positions = {p["id"]: p["singular_name"] for p in bootstrap.get("element_types", [])}

    event_ids = [e["id"] for e in events]
    selected_event = st.selectbox(
        "الجولة المراد تحليلها",
        options=event_ids,
        index=(event_ids.index(DEFAULT_EVENT) if DEFAULT_EVENT in event_ids else 0),
        format_func=lambda n: f"GW{n} — {next((e.get('name','') for e in events if e['id']==n), '')}"
    )

    st.success("تم جلب بيانات الحساب وبيانات الموسم من واجهة FPL.")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Overall Rank", num(entry.get("summary_overall_rank")))
    c2.metric("Overall Points", num(entry.get("summary_overall_points")))
    c3.metric("Last GW Points", num(entry.get("summary_event_points")))
    c4.metric("Team Value", money(entry.get("last_deadline_value")))

    c5, c6, c7 = st.columns(3)
    c5.metric("Bank", money(entry.get("last_deadline_bank")))
    c6.metric("Current Season GW", num(entry.get("current_event")))
    c7.metric("Players in Feed", num(len(players)))

    st.divider()
    st.subheader(f"Squad Snapshot · GW{selected_event}")
    picks_data = api_get(f"entry/{ENTRY_ID}/event/{selected_event}/picks/")
    picks = picks_data.get("picks", [])
    rows = []
    for pick in picks:
        p = players.get(pick.get("element"), {})
        rows.append({
            "Slot": pick.get("position"),
            "Player": p.get("web_name", "Unknown"),
            "Position": positions.get(p.get("element_type"), "—"),
            "Club": teams.get(p.get("team"), "—"),
            "Price": money(p.get("now_cost")),
            "Role": "Starting XI" if pick.get("position", 99) <= 11 else "Bench",
            "Captain": "C" if pick.get("is_captain") else "",
            "Vice": "VC" if pick.get("is_vice_captain") else "",
        })
    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        st.info(f"Active chip: {picks_data.get('active_chip') or 'None'}")
    else:
        st.warning("No picks were returned for this gameweek. It may not have been finalized or exposed yet.")

    st.divider()
    st.subheader("Data Health")
    d1, d2, d3 = st.columns(3)
    d1.metric("Clubs", len(teams))
    d2.metric("Gameweeks", len(events))
    d3.metric("Squad picks", len(picks))

    with st.expander("Raw account identity"):
        st.json({
            "entry": ENTRY_ID,
            "team_name_from_api": entry.get("name"),
            "manager": f"{entry.get('player_first_name','')} {entry.get('player_last_name','')}".strip(),
            "selected_event": selected_event
        })

    st.caption("Read-only prototype. No password, cookies, transfers, chip activation, or account changes are used.")
except requests.HTTPError as e:
    st.error("FPL API returned an HTTP error. The public endpoint may be temporarily unavailable or the selected event data may not be open.")
    st.code(str(e))
except requests.RequestException as e:
    st.error("Could not reach the FPL data endpoint. Check the app's internet access and retry.")
    st.code(str(e))
except Exception as e:
    st.error("Unexpected data or application error.")
    st.code(str(e))
