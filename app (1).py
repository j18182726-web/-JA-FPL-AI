import requests
import streamlit as st
import pandas as pd
from collections import defaultdict

ENTRY_ID = 10648566
TEAM_NAME = "Abujbran FC"
MANAGER_NAME = "Abujbran Al-Hawthari"
DEFAULT_EVENT = 17
API = "https://fantasy.premierleague.com/api/"
HEADERS = {"User-Agent": "Mozilla/5.0 JA-FPL-AI/2.0", "Accept": "application/json"}

st.set_page_config(page_title="JA FPL AI | Abujbran FC", page_icon="⚽", layout="wide")
st.markdown("""
<style>
.main {background:#0b1220}
.block-container {padding-top:1.2rem;max-width:1500px}
[data-testid="stMetric"] {background:#121e31;padding:13px;border:1px solid #26364d;border-radius:12px}
</style>
""", unsafe_allow_html=True)

st.title("⚽ JA FPL AI")
st.caption("Autonomous Fantasy Premier League Analyst · Stage 2: Intelligence Engine")
st.markdown(f"### {TEAM_NAME}  \n**Manager:** {MANAGER_NAME}　·　**Entry ID:** `{ENTRY_ID}`")

@st.cache_data(ttl=300, show_spinner=False)
def api_get(path):
    response = requests.get(API + path.lstrip("/"), headers=HEADERS, timeout=25)
    response.raise_for_status()
    return response.json()

def val(x, default=None):
    try:
        return default if x in (None, "", "-", "—") else float(x)
    except (TypeError, ValueError):
        return default

def money(x):
    return "—" if x is None else f"£{x/10:.1f}m"

def fixtures_for(fixtures, team_id, event):
    out=[]
    for f in fixtures:
        if f.get("event") != event: continue
        if f.get("team_h") == team_id:
            out.append((f.get("team_a"), "H", f.get("team_h_difficulty",3)))
        elif f.get("team_a") == team_id:
            out.append((f.get("team_h"), "A", f.get("team_a_difficulty",3)))
    return out

def availability(p):
    chance=p.get("chance_of_playing_next_round")
    if chance is not None and chance < 100: return f"{chance}% chance"
    return {"a":"Available","d":"Doubtful","i":"Injured","s":"Suspended","u":"Unavailable","n":"Unavailable"}.get(p.get("status"),"Unknown")

def estimate(p, fx):
    form=val(p.get("form"),0) or 0
    ppg=val(p.get("points_per_game"),0) or 0
    ep=val(p.get("ep_next"))
    base=ep if ep is not None else .55*form+.45*ppg
    if fx:
        avg=sum(x[2] for x in fx)/len(fx)
        factor=max(.78,min(1.22,1.12-(avg-1)*.06))
    else: factor=1
    mins=val(p.get("minutes"),0) or 0
    mins_factor=.65 if mins<180 else (.88 if mins<450 else 1)
    chance=p.get("chance_of_playing_next_round")
    avail=max(0,min(1,chance/100)) if chance is not None else (0.55 if p.get("status") in ("i","s","u","n") else 1)
    return max(0,base*factor*mins_factor*avail)

try:
    with st.spinner("Loading official FPL data..."):
        boot=api_get("bootstrap-static/")
        entry=api_get(f"entry/{ENTRY_ID}/")
        fixtures=api_get("fixtures/")
    events=boot.get("events",[])
    players={p["id"]:p for p in boot.get("elements",[])}
    teams={t["id"]:t["name"] for t in boot.get("teams",[])}
    positions={p["id"]:p["singular_name"] for p in boot.get("element_types",[])}
    event_ids=[e["id"] for e in events]
    default=event_ids.index(DEFAULT_EVENT) if DEFAULT_EVENT in event_ids else max(0,len(event_ids)-1)
    gw=st.selectbox("الجولة المراد تحليلها",event_ids,index=default,format_func=lambda n:f"GW{n}")
    picks_data=api_get(f"entry/{ENTRY_ID}/event/{gw}/picks/")
    picks=picks_data.get("picks",[])
    squad=[players[x["element"]] for x in picks if x.get("element") in players]
    fx_by_team={tid:fixtures_for(fixtures,tid,gw) for tid in teams}
    def fixture_text(p):
        fs=fx_by_team.get(p.get("team"),[])
        return ", ".join(f"{teams.get(opp,'?')} ({venue})" for opp,venue,diff in fs) or "No fixture listed"
    proj={p["id"]:estimate(p,fx_by_team.get(p.get("team"),[])) for p in squad}

    st.success("Connected to official public FPL data · Read-only")
    cols=st.columns(4)
    cols[0].metric("Overall Rank",f"{entry.get('summary_overall_rank',0):,}")
    cols[1].metric("Overall Points",f"{entry.get('summary_overall_points',0):,}")
    cols[2].metric("Last GW Points",f"{entry.get('summary_event_points',0):,}")
    cols[3].metric("Team Value",money(entry.get("last_deadline_value")))
    cols=st.columns(3)
    cols[0].metric("Bank",money(entry.get("last_deadline_bank")))
    cols[1].metric("Players in feed",len(players))
    cols[2].metric("Active chip",picks_data.get("active_chip") or "None")

    t1,t2,t3,t4=st.tabs(["📋 Squad Analysis","© Captaincy","🔁 Transfer Lab","🔎 Player Market"])
    with t1:
        st.subheader(f"Squad Intelligence · GW{gw}")
        rows=[]
        for pick in picks:
            p=players.get(pick.get("element"))
            if not p: continue
            rows.append({"Slot":pick.get("position"),"Player":p.get("web_name"),
              "Position":positions.get(p.get("element_type")),"Club":teams.get(p.get("team")),
              "Price":money(p.get("now_cost")),"Form":val(p.get("form")),
              "FPL xPts":val(p.get("ep_next")),"JA estimate":round(estimate(p,fx_by_team.get(p.get("team"),[])),2),
              "Fixture":fixture_text(p),"Availability":availability(p),
              "Role":"Starting XI" if pick.get("position",99)<=11 else "Bench",
              "Captain":"C" if pick.get("is_captain") else "","Vice":"VC" if pick.get("is_vice_captain") else ""})
        st.metric("Starting XI estimate",f"{sum(r['JA estimate'] for r in rows if r['Role']=='Starting XI'):.1f}")
        st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
        st.caption("JA estimate is a heuristic, not a guaranteed score or official FPL projection.")
    with t2:
        st.subheader("Captaincy ranking")
        candidates=[]
        for pick in picks:
            p=players.get(pick.get("element"))
            if not p or pick.get("position",99)>11: continue
            estimate_pts=proj.get(p["id"],0)
            form=val(p.get("form"),0) or 0
            candidates.append({"Player":p.get("web_name"),"Club":teams.get(p.get("team")),
              "JA captain score":round(.85*estimate_pts+.15*min(form,10),2),
              "JA estimate":round(estimate_pts,2),"Form":form,"Fixture":fixture_text(p),
              "Availability":availability(p)})
        candidates.sort(key=lambda x:x["JA captain score"],reverse=True)
        if candidates:
            c=st.columns(2)
            c[0].metric("Captain candidate",candidates[0]["Player"],f"{candidates[0]['JA captain score']:.2f} score")
            if len(candidates)>1:c[1].metric("Vice-captain candidate",candidates[1]["Player"])
            st.dataframe(pd.DataFrame(candidates),use_container_width=True,hide_index=True)
        st.info("Check press conferences and confirmed lineups before the deadline. Ranking is model-based, not a guarantee.")
    with t3:
        st.subheader("Transfer Lab · One-transfer shortlist")
        bank=val(entry.get("last_deadline_bank"),0) or 0
        squad_ids={p["id"] for p in squad}
        club_counts=defaultdict(int)
        for p in squad: club_counts[p["team"]]+=1
        ideas=[]
        for sold in squad:
            budget=(val(sold.get("now_cost"),0) or 0)+bank
            old=estimate(sold,fx_by_team.get(sold.get("team"),[]))
            for target in players.values():
                if target["id"] in squad_ids or target.get("element_type")!=sold.get("element_type"):continue
                price=val(target.get("now_cost"),9999) or 9999
                if price>budget or club_counts[target.get("team") ]>=3:continue
                new=estimate(target,fx_by_team.get(target.get("team"),[]))
                gain=new-old
                if gain>.25:
                    ideas.append({"Sell":sold.get("web_name"),"Buy":target.get("web_name"),
                      "Sell price":money(sold.get("now_cost")),"Buy price":money(price),
                      "Net cost":money(price-(val(sold.get("now_cost"),0) or 0)),
                      "Estimated GW gain":round(gain,2),"Fixture":fixture_text(target),
                      "Status":availability(target),"_gain":gain})
        ideas.sort(key=lambda x:x["_gain"],reverse=True)
        if ideas:
            st.dataframe(pd.DataFrame(ideas[:25]).drop(columns="_gain"),use_container_width=True,hide_index=True)
        else:st.info("No affordable positive-gain one-transfer swap found by this model.")
        st.caption("Does not include hit costs, price-change risk, future fixtures or your long-term transfer strategy. Recommendations only.")
    with t4:
        st.subheader("Player Market")
        pos_names=list(positions.values())
        chosen=st.selectbox("Position",pos_names)
        max_price=st.slider("Maximum price (£m)",3.5,15.5,15.5,.1)
        min_minutes=st.slider("Minimum minutes",0,1500,180,90)
        rows=[]
        pos_id=next(k for k,v in positions.items() if v==chosen)
        for p in players.values():
            if p.get("element_type")!=pos_id or (val(p.get("now_cost"),9999) or 9999)>max_price*10:continue
            mins=val(p.get("minutes"),0) or 0
            if mins<min_minutes:continue
            rows.append({"Player":p.get("web_name"),"Club":teams.get(p.get("team")),
              "Price":money(p.get("now_cost")),"Form":val(p.get("form")),
              "FPL xPts":val(p.get("ep_next")),"JA estimate":round(estimate(p,fx_by_team.get(p.get("team"),[])),2),
              "Ownership %":val(p.get("selected_by_percent")),"Minutes":int(mins),
              "Fixture":fixture_text(p),"Status":availability(p)})
        rows.sort(key=lambda x:x["JA estimate"],reverse=True)
        st.dataframe(pd.DataFrame(rows[:60]),use_container_width=True,hide_index=True)
        st.caption("Low ownership alone does not make a player a good pick.")
    with st.expander("🧠 Model, assumptions & data"):
        st.markdown("""
- Primary projection: official FPL `ep_next`, when available.
- Fallback: 55% form + 45% points per game.
- Fixture adjustment: bounded multiplier from FPL difficulty rating.
- Minutes and availability adjustments reduce estimates for uncertain players.
- Captain ranking combines estimated points and a small form component.
- Transfer Lab checks affordability, same position and maximum three players per club.

This is a transparent heuristic engine, not a trained predictive model. Public FPL endpoints may change. Data refreshes every five minutes.
        """)
    st.caption("JA FPL AI · Stage 2 · Read-only · No password, cookies, transfers or chip activation.")
except requests.RequestException as e:
    st.error("Could not reach the public FPL API. Retry shortly.")
    st.code(str(e))
except Exception as e:
    st.error("Unexpected application/data error.")
    st.exception(e)
