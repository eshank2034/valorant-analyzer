import time
import urllib.parse
from datetime import datetime
import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="your valorant progress", layout="wide")


@st.cache_data(ttl=86400, show_spinner=False)
def fetch_valorant_media_assets():
    """Fetches map and agent artwork URLs from valorant-api.com."""
    map_imgs = {}
    agent_imgs = {}
    try:
        m_res = requests.get("https://valorant-api.com/v1/maps", timeout=15)
        if m_res.status_code == 200:
            for item in m_res.json().get("data", []):
                name = str(item.get("displayName", "")).strip()
                img = item.get("splash") or item.get("listViewIcon") or item.get("displayIcon")
                if name and img:
                    map_imgs[name.lower()] = img
    except Exception:
        pass

    try:
        a_res = requests.get("https://valorant-api.com/v1/agents?isPlayableCharacter=true", timeout=15)
        if a_res.status_code == 200:
            for item in a_res.json().get("data", []):
                name = str(item.get("displayName", "")).strip()
                img = item.get("fullPortrait") or item.get("background") or item.get("displayIcon")
                if name and img:
                    agent_imgs[name.lower()] = img
    except Exception:
        pass

    return map_imgs, agent_imgs


# Base pure-black + purple theme
st.markdown(
    """
    <style>
        .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
            background-color: #000000 !important;
            color: #ffffff !important;
        }
        [data-testid="stSidebar"] {
            background-color: #09090b !important;
            border-right: 1px solid rgba(139, 92, 246, 0.35);
        }
        h1, h2, h3, h4, h5, h6, p, label, span, div, .stMarkdown {
            color: #ffffff;
        }
        .stButton > button, .stDownloadButton > button {
            background-color: #7c3aed !important;
            color: #ffffff !important;
            border: 1px solid #9333ea !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
        }
        .stButton > button:hover, .stDownloadButton > button:hover {
            background-color: #6d28d9 !important;
            border-color: #a855f7 !important;
            color: #ffffff !important;
        }
        .stButton > button:focus, .stDownloadButton > button:focus {
            box-shadow: 0 0 0 0.2rem rgba(139, 92, 246, 0.45) !important;
        }
        .best-showcase-card {
            position: relative;
            border-radius: 14px;
            padding: 22px 24px;
            min-height: 175px;
            border: 1px solid rgba(168, 85, 247, 0.45);
            background-size: cover;
            background-position: center;
            overflow: hidden;
            display: flex;
            flex-direction: column;
            justify-content: center;
        }
        .best-tag {
            font-size: 0.78rem;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: #c4b5fd;
            font-weight: 700;
            margin-bottom: 6px;
        }
        .best-title {
            font-size: 1.7rem;
            font-weight: 800;
            color: #ffffff;
            line-height: 1.15;
            margin-bottom: 8px;
        }
        .best-meta {
            font-size: 0.95rem;
            color: #f3f4f6;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

secret_api_key = ""
try:
    if "HENRIK_API_KEY" in st.secrets:
        secret_api_key = str(st.secrets["HENRIK_API_KEY"]).strip()
except Exception:
    secret_api_key = ""

map_imgs, agent_imgs = fetch_valorant_media_assets()

with st.sidebar:
    st.header("Player Lookup")
    riot_name = st.text_input("Riot Name", value="", placeholder="Enter Riot Name")
    riot_tag = st.text_input("Tag (without #)", value="", placeholder="Enter Tag")
    region = st.selectbox("Region", ["ap", "eu", "na", "kr", "latam", "br"], index=0)
    match_count = st.slider("Matches to Analyze", min_value=10, max_value=100, value=100, step=10)

    # Only show API key input if no secret key is configured on the host
    if secret_api_key:
        active_api_key = secret_api_key
    else:
        active_api_key = st.text_input(
            "HenrikDev API Key (Local Fallback)",
            value="",
            type="password",
            help="Add HENRIK_API_KEY in Streamlit Secrets so this box stays hidden publicly.",
        ).strip()

    analyze_btn = st.button("Analyze & Build Report", type="primary")

# Automatically fade the player's Best Map splash across the black background at 0.82
best_map_key = st.session_state.get("best_map_key", "")
bg_map_url = map_imgs.get(best_map_key, "")
if bg_map_url:
    st.markdown(
        f"""
        <style>
            .stApp, [data-testid="stAppViewContainer"] {{
                background: linear-gradient(
                    rgba(0, 0, 0, 0.82),
                    rgba(0, 0, 0, 0.82)
                ), url('{bg_map_url}') !important;
                background-size: cover !important;
                background-position: center !important;
                background-attachment: fixed !important;
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )

st.markdown("# your valorant progress")
st.caption("Up to 100-match competitive analytics, total RR delta, best map/agent showcase, player comparison, and clip coaching.")


def parse_match(m: dict, name: str, tag: str):
    meta = m.get("metadata", {})
    me = next(
        (
            p
            for p in m.get("players", [])
            if p.get("name", "").lower() == name.strip().lower()
            and p.get("tag", "").lower() == tag.strip().lstrip("#").lower()
        ),
        None,
    )
    if not me:
        return None

    my_team_id = me.get("team_id")
    my_team = next((t for t in m.get("teams", []) if t.get("team_id") == my_team_id), None)
    if not my_team:
        return None

    rounds_won = my_team.get("rounds", {}).get("won", 0)
    rounds_lost = my_team.get("rounds", {}).get("lost", 0)
    total_rounds = max(rounds_won + rounds_lost, 1)
    result = "WIN" if my_team.get("won") else "LOSS"

    stats = me.get("stats", {})
    dmg = stats.get("damage", {})
    kills = stats.get("kills", 0)
    deaths = stats.get("deaths", 0)
    assists = stats.get("assists", 0)
    hs = stats.get("headshots", 0)
    bs = stats.get("bodyshots", 0)
    ls = stats.get("legshots", 0)
    total_shots = max(hs + bs + ls, 1)
    dmg_dealt = dmg.get("dealt", 0)
    dmg_received = dmg.get("received", 0)

    started_raw = meta.get("started_at", "")
    try:
        played_dt = datetime.fromisoformat(started_raw.replace("Z", "+00:00"))
        played_at = played_dt.strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        played_at = str(started_raw)

    return {
        "Match ID": meta.get("match_id", ""),
        "Played At": played_at,
        "Map": meta.get("map", {}).get("name", "Unknown"),
        "Agent": me.get("agent", {}).get("name", "Unknown"),
        "Result": result,
        "Rounds Won": rounds_won,
        "Rounds Lost": rounds_lost,
        "Total Rounds": total_rounds,
        "Score": f"{rounds_won}-{rounds_lost}",
        "Close Game": abs(rounds_won - rounds_lost) <= 3 or total_rounds >= 24,
        "Kills": kills,
        "Deaths": deaths,
        "Assists": assists,
        "K/D": round(kills / max(deaths, 1), 2),
        "KDA": round((kills + assists) / max(deaths, 1), 2),
        "KPR": round(kills / total_rounds, 2),
        "DPR": round(deaths / total_rounds, 2),
        "ACS": round(stats.get("score", 0) / total_rounds, 0),
        "ADR": round(dmg_dealt / total_rounds, 1),
        "Dmg Taken/R": round(dmg_received / total_rounds, 1),
        "Dmg Delta/R": round((dmg_dealt - dmg_received) / total_rounds, 1),
        "HS%": round((hs / total_shots) * 100, 1),
        "Body%": round((bs / total_shots) * 100, 1),
        "Leg%": round((ls / total_shots) * 100, 1),
    }


def fetch_rr_map(api_key: str, name: str, tag: str, reg: str) -> dict:
    safe_name = urllib.parse.quote(name.strip())
    safe_tag = urllib.parse.quote(tag.strip().lstrip("#"))
    safe_reg = reg.strip().lower()
    headers = {"Authorization": api_key.strip()}
    rr_by_match = {}

    urls = [
        f"https://api.henrikdev.xyz/valorant/v2/stored-mmr-history/{safe_reg}/pc/{safe_name}/{safe_tag}?size=100",
        f"https://api.henrikdev.xyz/valorant/v2/mmr-history/{safe_reg}/pc/{safe_name}/{safe_tag}",
        f"https://api.henrikdev.xyz/valorant/v1/mmr-history/{safe_reg}/{safe_name}/{safe_tag}",
    ]
    for url in urls:
        try:
            res = requests.get(url, headers=headers, timeout=18)
            if res.status_code == 200:
                payload = res.json().get("data", [])
                entries = payload.get("history", payload) if isinstance(payload, dict) else payload
                if isinstance(entries, list):
                    for item in entries:
                        if not isinstance(item, dict):
                            continue
                        mid = item.get("match_id") or item.get("matchId")
                        delta = item.get("last_change")
                        if delta is None:
                            delta = item.get("rr_change")
                        if delta is None:
                            delta = item.get("mmr_change_to_last_game")
                        if mid and delta is not None:
                            try:
                                rr_by_match[mid] = int(delta)
                            except (TypeError, ValueError):
                                pass
                if rr_by_match:
                    break
        except Exception:
            pass
    return rr_by_match


@st.cache_data(ttl=600, show_spinner=False)
def fetch_matches_cached(api_key: str, name: str, tag: str, reg: str, total_needed: int):
    safe_name = urllib.parse.quote(name.strip())
    safe_tag = urllib.parse.quote(tag.strip().lstrip("#"))
    safe_reg = reg.strip().lower()
    headers = {"Authorization": api_key.strip()}

    rr_by_match = fetch_rr_map(api_key, name, tag, reg)

    rows = []
    seen_ids = set()
    status_note = ""

    stored_url = (
        f"https://api.henrikdev.xyz/valorant/v1/stored-matches/"
        f"{safe_reg}/{safe_name}/{safe_tag}?mode=competitive&size={total_needed}"
    )
    try:
        s_res = requests.get(stored_url, headers=headers, timeout=22)
        if s_res.status_code == 429:
            time.sleep(3)
            s_res = requests.get(stored_url, headers=headers, timeout=22)
        if s_res.status_code == 200:
            for m in s_res.json().get("data", []):
                meta = m.get("meta", {})
                mid = meta.get("id")
                if not mid or mid in seen_ids:
                    continue
                stats = m.get("stats", {})
                teams = m.get("teams", {})
                my_team = str(stats.get("team", "")).lower()
                rounds_won = teams.get(my_team, 0) if my_team in ("red", "blue") else 0
                enemy_team = "blue" if my_team == "red" else "red"
                rounds_lost = teams.get(enemy_team, 0)
                total_rounds = max(rounds_won + rounds_lost, 1)
                result = "WIN" if rounds_won > rounds_lost else "LOSS"

                shots = stats.get("shots", {})
                hs = shots.get("head", 0)
                bs = shots.get("body", 0)
                ls = shots.get("leg", 0)
                total_shots = max(hs + bs + ls, 1)
                kills = stats.get("kills", 0)
                deaths = stats.get("deaths", 0)
                assists = stats.get("assists", 0)
                dmg = stats.get("damage", {})
                dmg_dealt = dmg.get("made", 0)
                dmg_received = dmg.get("received", 0)

                started_raw = meta.get("started_at", "")
                try:
                    played_dt = datetime.fromisoformat(started_raw.replace("Z", "+00:00"))
                    played_at = played_dt.strftime("%Y-%m-%d %H:%M:%S")
                except Exception:
                    played_at = str(started_raw)

                seen_ids.add(mid)
                rows.append({
                    "Match ID": mid,
                    "Played At": played_at,
                    "Map": meta.get("map", {}).get("name", "Unknown"),
                    "Agent": stats.get("character", {}).get("name", "Unknown"),
                    "Result": result,
                    "Rounds Won": rounds_won,
                    "Rounds Lost": rounds_lost,
                    "Total Rounds": total_rounds,
                    "Score": f"{rounds_won}-{rounds_lost}",
                    "Close Game": abs(rounds_won - rounds_lost) <= 3 or total_rounds >= 24,
                    "Kills": kills,
                    "Deaths": deaths,
                    "Assists": assists,
                    "K/D": round(kills / max(deaths, 1), 2),
                    "KDA": round((kills + assists) / max(deaths, 1), 2),
                    "KPR": round(kills / total_rounds, 2),
                    "DPR": round(deaths / total_rounds, 2),
                    "ACS": round(stats.get("score", 0) / total_rounds, 0),
                    "ADR": round(dmg_dealt / total_rounds, 1),
                    "Dmg Taken/R": round(dmg_received / total_rounds, 1),
                    "Dmg Delta/R": round((dmg_dealt - dmg_received) / total_rounds, 1),
                    "HS%": round((hs / total_shots) * 100, 1),
                    "Body%": round((bs / total_shots) * 100, 1),
                    "Leg%": round((ls / total_shots) * 100, 1),
                    "RR Change": rr_by_match.get(mid, None),
                })
        elif s_res.status_code == 429:
            status_note = "HenrikDev temporarily rate-limited requests; wait ~30s and click Analyze again for remaining matches."
    except Exception:
        pass

    if len(rows) < total_needed and not status_note:
        batch_size = 10
        batches = (total_needed + batch_size - 1) // batch_size
        for i in range(batches):
            if len(rows) >= total_needed:
                break
            url = (
                f"https://api.henrikdev.xyz/valorant/v4/matches/{safe_reg}/pc/"
                f"{safe_name}/{safe_tag}?mode=competitive&size={batch_size}&start={i * batch_size}"
            )
            res = requests.get(url, headers=headers, timeout=25)
            if res.status_code == 429:
                time.sleep(3)
                res = requests.get(url, headers=headers, timeout=25)
                if res.status_code == 429:
                    if not rows:
                        res.raise_for_status()
                    status_note = (
                        f"Loaded {len(rows)} matches before hitting HenrikDev's per-minute rate limit. "
                        "Wait ~30 seconds and re-run to fetch more."
                    )
                    break
            if res.status_code != 200:
                if i == 0 and not rows:
                    res.raise_for_status()
                break
            matches = res.json().get("data", [])
            if not matches:
                break
            for m in matches:
                if len(rows) >= total_needed:
                    break
                mid = m.get("metadata", {}).get("match_id")
                if mid and mid in seen_ids:
                    continue
                parsed = parse_match(m, name, tag)
                if parsed:
                    if mid:
                        seen_ids.add(mid)
                    parsed["RR Change"] = rr_by_match.get(mid, None)
                    rows.append(parsed)
            if len(matches) < batch_size:
                break
            if i < batches - 1:
                time.sleep(1.2)

    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.sort_values("Played At", ascending=True).reset_index(drop=True)
        df["Match #"] = range(1, len(df) + 1)
        df["Rolling 10 ACS"] = df["ACS"].rolling(10, min_periods=1).mean().round(0)
        df["Rolling 10 K/D"] = df["K/D"].rolling(10, min_periods=1).mean().round(2)
        df["Rolling 10 ADR"] = df["ADR"].rolling(10, min_periods=1).mean().round(1)
        df["Rolling 10 HS%"] = df["HS%"].rolling(10, min_periods=1).mean().round(1)
    return df, status_note


def get_best_group_info(sub: pd.DataFrame, col: str) -> dict:
    if sub.empty or col not in sub.columns:
        return {"name": "N/A", "summary": "No data", "games": 0, "wr": 0.0, "acs": 0.0}
    grouped = (
        sub.groupby(col)
        .agg(
            Games=("Result", "count"),
            Win_Rate=("Result", lambda s: float((s == "WIN").mean() * 100)),
            Avg_ACS=("ACS", "mean"),
        )
        .reset_index()
    )
    filtered = grouped[grouped["Games"] >= 2]
    pool = filtered if not filtered.empty else grouped
    best = pool.sort_values(by=["Win_Rate", "Avg_ACS", "Games"], ascending=False).iloc[0]
    name_val = str(best[col])
    wr_val = float(best["Win_Rate"])
    games_val = int(best["Games"])
    acs_val = float(best["Avg_ACS"])
    return {
        "name": name_val,
        "games": games_val,
        "wr": wr_val,
        "acs": acs_val,
        "summary": f"{name_val} ({wr_val:.0f}% WR · {games_val}g · {acs_val:.0f} ACS)",
    }


def classify_playstyle_and_weakspot(sub: pd.DataFrame) -> dict:
    avg_kpr = float(sub["KPR"].mean())
    avg_dpr = float(sub["DPR"].mean())
    avg_adr = float(sub["ADR"].mean())
    avg_hs = float(sub["HS%"].mean())
    avg_taken = float(sub["Dmg Taken/R"].mean())
    avg_delta = float(sub["Dmg Delta/R"].mean())

    if avg_kpr >= 0.78 and avg_adr >= 150 and avg_dpr >= 0.75:
        playstyle = "Aggressive Duelist / Entry Pressure"
        playstyle_desc = "High round-impact fragging and damage output with frequent early or mid-round engagements."
    elif avg_dpr <= 0.65 and avg_kpr >= 0.65:
        playstyle = "Disciplined Anchor / Survival Trader"
        playstyle_desc = "Low deaths per round with steady frag output—holding space and trading cleanly."
    elif avg_hs >= 28.0:
        playstyle = "Precision Aim / Tap-Burst Duels"
        playstyle_desc = "Strong headshot conversion reflecting clean crosshair placement in 1v1 fights."
    else:
        playstyle = "Balanced / Utility-Support Hybrid"
        playstyle_desc = "Steady round-to-round pacing across damage, trades, and team execution."

    close_df = sub[sub["Close Game"]]
    close_wr = float((close_df["Result"] == "WIN").mean() * 100) if not close_df.empty else None

    if avg_dpr > 0.78 and avg_delta < 0:
        weak_spot = "High Deaths/Round & Negative Damage Trade"
        weak_fix = "Avoid dry-peeking or wide swings without utility/trade support when numbers are even."
    elif avg_taken > 155:
        weak_spot = "Taking Heavy Damage Per Round"
        weak_fix = "Use off-angles, jiggle-peek for info, and fall back once tagged instead of over-committing."
    elif avg_hs < 18.0:
        weak_spot = "Low Headshot Conversion"
        weak_fix = "Keep crosshair pre-aimed at head level before peeking and use controlled bursts."
    elif close_wr is not None and len(close_df) >= 3 and close_wr < 45.0:
        weak_spot = "Closing Out Tight / Overtime Rounds"
        weak_fix = "Play numbers, clock, and crossfires in close late rounds instead of solo peeks."
    else:
        weak_spot = "Mid-Round Consistency Under Pressure"
        weak_fix = "Review early deaths without a trade and tighten default positioning."

    top_map = sub["Map"].mode().iloc[0] if not sub["Map"].empty else "N/A"
    top_map_wr = float((sub[sub["Map"] == top_map]["Result"] == "WIN").mean() * 100) if top_map != "N/A" else 0.0
    top_agent = sub["Agent"].mode().iloc[0] if not sub["Agent"].empty else "N/A"
    top_agent_wr = float((sub[sub["Agent"] == top_agent]["Result"] == "WIN").mean() * 100) if top_agent != "N/A" else 0.0

    return {
        "playstyle": playstyle,
        "playstyle_desc": playstyle_desc,
        "weak_spot": weak_spot,
        "weak_fix": weak_fix,
        "top_map": f"{top_map} ({top_map_wr:.0f}% WR)",
        "top_agent": f"{top_agent} ({top_agent_wr:.0f}% WR)",
        "best_map": get_best_group_info(sub, "Map"),
        "best_agent": get_best_group_info(sub, "Agent"),
    }


def render_faded_bg_card(label: str, info: dict, img_url: str):
    bg_layer = (
        f"linear-gradient(90deg, rgba(0,0,0,0.88) 0%, rgba(0,0,0,0.62) 55%, rgba(0,0,0,0.35) 100%), "
        f"url('{img_url}')"
        if img_url
        else "linear-gradient(135deg, rgba(124,58,237,0.35), rgba(0,0,0,0.95))"
    )
    st.markdown(
        f"""
        <div class="best-showcase-card" style="background-image: {bg_layer};">
            <div class="best-tag">{label}</div>
            <div class="best-title">{info["name"]}</div>
            <div class="best-meta">{info["wr"]:.0f}% Win Rate · {info["games"]} Matches · {info["acs"]:.0f} Avg ACS</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def compute_total_rr(sub: pd.DataFrame):
    if "RR Change" not in sub.columns:
        return None, 0
    valid_rr = sub["RR Change"].dropna()
    if valid_rr.empty:
        return None, 0
    return int(valid_rr.sum()), int(len(valid_rr))


def build_clip_dos_donts(sub: pd.DataFrame, clip_context: str) -> tuple[list[str], list[str]]:
    dos = []
    donts = []

    avg_dpr = float(sub["DPR"].mean())
    avg_hs = float(sub["HS%"].mean())
    avg_taken = float(sub["Dmg Taken/R"].mean())
    avg_delta = float(sub["Dmg Delta/R"].mean())

    # Tailored by player's actual stats
    if avg_dpr > 0.72:
        dos.append("Pair your peeks with a teammate's timing or utility so someone can trade you immediately.")
        donts.append("Do NOT dry-peek deep angles alone early in the round where you cannot fall back.")
    else:
        dos.append("Keep using disciplined survival spacing and hold high-percentage crossfires.")
        donts.append("Do NOT give up safe post-plant or anchor positions for ego duels.")

    if avg_hs < 22.0:
        dos.append("Pre-aim head height at the exact corner edge before strafing out.")
        donts.append("Do NOT crouch-spray full magazines at mid-to-long range when a 2-3 bullet burst resets faster.")
    else:
        dos.append("Maintain calm crosshair discipline and micro-adjust onto head level before firing.")
        donts.append("Do NOT over-flick past the target or commit to wide swings when already tagged.")

    if avg_taken > 145 or avg_delta < 0:
        dos.append("Jiggle-peek for info first and step behind cover as soon as you take damage.")
        donts.append("Do NOT stay exposed in the open trying to finish a kill after losing half your HP.")
    else:
        dos.append("Keep winning damage trades by taking favorable angles and disengaging cleanly.")
        donts.append("Do NOT chase low-HP enemies into un-cleared flanks or utility traps.")

    # Tailored by what the player selects for the clip scenario
    if clip_context == "Entry / Attack Push":
        dos.append("Wait for smokes, flashes, or recon to land before crossing chokepoints.")
        donts.append("Do NOT stop dead in the choke doorway—clear past the entry lane so teammates can follow.")
    elif clip_context == "Retake / Post-Plant":
        dos.append("Play off time, audio cues, and teammate utility together instead of rushing one by one.")
        donts.append("Do NOT peek solo against two defenders watching the spike at the same time.")
    elif clip_context == "Clutch / 1vX":
        dos.append("Isolate 1v1 fights using cover/walls and force enemies to walk into you.")
        donts.append("Do NOT take a fair 1v2 or 1v3 aim fight when you can delay or split attention.")

    return dos, donts


if analyze_btn or "active_player" in st.session_state:
    active_name = riot_name.strip() if analyze_btn else st.session_state.get("active_name", "")
    active_tag = riot_tag.strip().lstrip("#") if analyze_btn else st.session_state.get("active_tag", "")
    active_reg = region if analyze_btn else st.session_state.get("active_reg", "ap")
    active_count = match_count if analyze_btn else st.session_state.get("active_count", 100)

    if not active_api_key:
        st.error("No HenrikDev API key configured. Add HENRIK_API_KEY in Streamlit Secrets.")
    elif not active_name or not active_tag:
        st.error("Please enter both a Riot Name and Tag in the sidebar.")
    else:
        try:
            with st.spinner(f"Loading up to {active_count} competitive matches for {active_name}#{active_tag}..."):
                df, status_note = fetch_matches_cached(active_api_key, active_name, active_tag, active_reg, active_count)

            if df.empty:
                st.warning("No competitive matches found for that Riot ID and region.")
            else:
                st.session_state["active_player"] = f"{active_name}#{active_tag}"
                st.session_state["active_name"] = active_name
                st.session_state["active_tag"] = active_tag
                st.session_state["active_reg"] = active_reg
                st.session_state["active_count"] = active_count

                total = len(df)
                profile = classify_playstyle_and_weakspot(df)
                st.session_state["best_map_key"] = profile["best_map"]["name"].lower()

                if status_note:
                    st.info(status_note)

                total_rr, rr_count = compute_total_rr(df)
                rr_display = f"{total_rr:+d} RR" if total_rr is not None else "N/A"
                rr_sub = f"Across {rr_count} matches with RR data" if total_rr is not None else "MMR history unavailable"

                st.subheader(f"Analytics for {st.session_state['active_player']} ({total} Matches)")

                st.markdown("### Best Map & Best Agent")
                bm_col, ba_col = st.columns(2)
                with bm_col:
                    best_map_name = profile["best_map"]["name"].lower()
                    render_faded_bg_card("Best Map", profile["best_map"], map_imgs.get(best_map_name, ""))
                with ba_col:
                    best_agent_name = profile["best_agent"]["name"].lower()
                    render_faded_bg_card("Best Agent", profile["best_agent"], agent_imgs.get(best_agent_name, ""))

                st.markdown("---")

                tab_prog, tab_clip, tab_compare, tab_trends, tab_maps, tab_log = st.tabs([
                    "Progress Report",
                    "Gameplay Clip Coach",
                    "Player Comparison",
                    "Trends & Mechanics",
                    "Maps & Agents",
                    "Full Match Log",
                ])

                with tab_prog:
                    with st.container(border=True):
                        st.markdown(f"### Playstyle & Weak Spot Profile ({total} Matches)")
                        p1, p2 = st.columns(2)
                        with p1:
                            st.markdown(f"**Detected Playstyle:** {profile['playstyle']}")
                            st.write(profile["playstyle_desc"])
                            st.caption(
                                f"Most Played Map: **{profile['top_map']}** · "
                                f"Most Played Agent: **{profile['top_agent']}**"
                            )
                        with p2:
                            st.markdown(f"**Primary Weak Spot:** {profile['weak_spot']}")
                            st.write(profile["weak_fix"])
                            st.caption(
                                f"Best Map: **{profile['best_map']['summary']}** · "
                                f"Best Agent: **{profile['best_agent']['summary']}**"
                            )

                    st.markdown("### Improvement Breakdown: First Half vs. Second Half")
                    mid = max(total // 2, 1)
                    early = df.iloc[:mid]
                    recent = df.iloc[mid:] if total > 1 else df

                    def stats_summary(sub):
                        return {
                            "Win Rate %": float((sub["Result"] == "WIN").mean() * 100),
                            "K/D": float(sub["K/D"].mean()),
                            "ACS": float(sub["ACS"].mean()),
                            "ADR": float(sub["ADR"].mean()),
                            "HS%": float(sub["HS%"].mean()),
                            "Dmg Delta/R": float(sub["Dmg Delta/R"].mean()),
                            "Deaths/R": float(sub["DPR"].mean()),
                        }

                    e_stats = stats_summary(early)
                    r_stats = stats_summary(recent)

                    c1, c2, c3, c4, c5 = st.columns(5)
                    c1.metric("Win Rate", f"{r_stats['Win Rate %']:.1f}%", f"{r_stats['Win Rate %'] - e_stats['Win Rate %']:+.1f}% vs early")
                    c2.metric("Average K/D", f"{r_stats['K/D']:.2f}", f"{r_stats['K/D'] - e_stats['K/D']:+.2f} vs early")
                    c3.metric("Average ACS", f"{r_stats['ACS']:.0f}", f"{r_stats['ACS'] - e_stats['ACS']:+.0f} vs early")
                    c4.metric("Headshot %", f"{r_stats['HS%']:.1f}%", f"{r_stats['HS%'] - e_stats['HS%']:+.1f}% vs early")
                    c5.metric("Total RR Gained / Lost", rr_display, rr_sub)

                    c6, c7, c8 = st.columns(3)
                    c6.metric("Average ADR", f"{r_stats['ADR']:.1f}", f"{r_stats['ADR'] - e_stats['ADR']:+.1f} vs early")
                    c7.metric("Damage Δ / Round", f"{r_stats['Dmg Delta/R']:+.1f}", f"{r_stats['Dmg Delta/R'] - e_stats['Dmg Delta/R']:+.1f} vs early")
                    c8.metric("Deaths / Round", f"{r_stats['Deaths/R']:.2f}", f"{r_stats['Deaths/R'] - e_stats['Deaths/R']:+.2f} vs early", delta_color="inverse")

                    comp_rows = []
                    for metric_name, lower_better in [
                        ("Win Rate %", False),
                        ("K/D", False),
                        ("ACS", False),
                        ("ADR", False),
                        ("HS%", False),
                        ("Dmg Delta/R", False),
                        ("Deaths/R", True),
                    ]:
                        ev = e_stats[metric_name]
                        rv = r_stats[metric_name]
                        diff = rv - ev
                        pct = (diff / abs(ev) * 100) if ev != 0 else 0.0
                        improved = (diff < 0) if lower_better else (diff > 0)
                        comp_rows.append({
                            "Metric": metric_name,
                            f"Oldest {len(early)} Matches": round(ev, 2),
                            f"Newest {len(recent)} Matches": round(rv, 2),
                            "Change": f"{diff:+.2f}",
                            "% Change": f"{pct:+.1f}%",
                            "Status": "Improved" if improved else "Declined" if diff != 0 else "Flat",
                        })
                    st.dataframe(pd.DataFrame(comp_rows), width="stretch", hide_index=True)

                    st.markdown("### Coach Takeaways")
                    wins = [r["Metric"] for r in comp_rows if r["Status"] == "Improved"]
                    drops = [r["Metric"] for r in comp_rows if r["Status"] == "Declined"]
                    if wins:
                        st.success(f"**Strengths trending up:** {', '.join(wins)}.")
                    if drops:
                        st.warning(f"**Areas to tighten up:** {', '.join(drops)}.")
                    if r_stats["Deaths/R"] > 0.78:
                        st.info("**Survivability note:** Your recent Deaths/Round is high (>0.78). Focus on trading teammates and playing off-angles instead of dry-peeking early.")
                    if r_stats["Dmg Delta/R"] > 10:
                        st.info("**Impact note:** You are consistently dealing more damage per round than you take—great duel efficiency.")

                with tab_clip:
                    st.markdown("### Gameplay Clip Review: What to Do & What Not to Do")
                    st.caption("Upload a gameplay clip to watch it alongside targeted Do's and Don'ts based on your match stats.")

                    clip_context = st.selectbox(
                        "Clip Situation",
                        ["General Duel / Round", "Entry / Attack Push", "Retake / Post-Plant", "Clutch / 1vX"],
                    )
                    uploaded_clip = st.file_uploader(
                        "Upload Gameplay Clip",
                        type=["mp4", "mov", "webm", "mkv"],
                    )
                    if uploaded_clip is not None:
                        st.video(uploaded_clip)

                    dos, donts = build_clip_dos_donts(df, clip_context)
                    d1, d2 = st.columns(2)
                    with d1:
                        st.markdown("#### What To Do")
                        for item in dos:
                            st.success(f"• {item}")
                    with d2:
                        st.markdown("#### What NOT To Do")
                        for item in donts:
                            st.error(f"• {item}")

                with tab_compare:
                    st.markdown("### Player vs. Player Comparison")
                    cp1, cp2, cp3 = st.columns([2, 2, 1])
                    with cp1:
                        opp_name = st.text_input("Compare With Riot Name", value="", placeholder="Enter Riot Name", key="opp_name")
                    with cp2:
                        opp_tag = st.text_input("Compare With Tag (without #)", value="", placeholder="Enter Tag", key="opp_tag")
                    with cp3:
                        opp_reg = st.selectbox("Region", ["ap", "eu", "na", "kr", "latam", "br"], index=0, key="opp_reg")

                    if st.button("Compare Players"):
                        if not opp_name.strip() or not opp_tag.strip():
                            st.error("Enter both a Riot Name and Tag for the second player.")
                        else:
                            with st.spinner(f"Fetching matches for {opp_name.strip()}#{opp_tag.strip().lstrip('#')}..."):
                                opp_df, _ = fetch_matches_cached(
                                    active_api_key, opp_name, opp_tag, opp_reg, active_count
                                )
                            if opp_df.empty:
                                st.warning("No competitive matches found for the second player.")
                            else:
                                opp_label = f"{opp_name.strip()}#{opp_tag.strip().lstrip('#')}"
                                opp_rr, _ = compute_total_rr(opp_df)

                                cmp_rows = [
                                    {
                                        "Stat": "Matches Analyzed",
                                        st.session_state["active_player"]: len(df),
                                        opp_label: len(opp_df),
                                    },
                                    {
                                        "Stat": "Win Rate %",
                                        st.session_state["active_player"]: round(float((df["Result"] == "WIN").mean() * 100), 1),
                                        opp_label: round(float((opp_df["Result"] == "WIN").mean() * 100), 1),
                                    },
                                    {
                                        "Stat": "Total RR Gained / Lost",
                                        st.session_state["active_player"]: f"{total_rr:+d}" if total_rr is not None else "N/A",
                                        opp_label: f"{opp_rr:+d}" if opp_rr is not None else "N/A",
                                    },
                                    {
                                        "Stat": "Average K/D",
                                        st.session_state["active_player"]: round(float(df["K/D"].mean()), 2),
                                        opp_label: round(float(opp_df["K/D"].mean()), 2),
                                    },
                                    {
                                        "Stat": "Average ACS",
                                        st.session_state["active_player"]: round(float(df["ACS"].mean()), 0),
                                        opp_label: round(float(opp_df["ACS"].mean()), 0),
                                    },
                                    {
                                        "Stat": "Average ADR",
                                        st.session_state["active_player"]: round(float(df["ADR"].mean()), 1),
                                        opp_label: round(float(opp_df["ADR"].mean()), 1),
                                    },
                                    {
                                        "Stat": "Headshot %",
                                        st.session_state["active_player"]: round(float(df["HS%"].mean()), 1),
                                        opp_label: round(float(opp_df["HS%"].mean()), 1),
                                    },
                                    {
                                        "Stat": "Deaths / Round",
                                        st.session_state["active_player"]: round(float(df["DPR"].mean()), 2),
                                        opp_label: round(float(opp_df["DPR"].mean()), 2),
                                    },
                                ]
                                st.dataframe(pd.DataFrame(cmp_rows), width="stretch", hide_index=True)

                with tab_trends:
                    st.markdown("### Rolling Performance Curves")
                    trend_df = df.set_index("Match #")
                    t1, t2 = st.columns(2)
                    with t1:
                        st.caption("ACS & Rolling 10-Match ACS")
                        st.line_chart(trend_df[["ACS", "Rolling 10 ACS"]])
                        st.caption("ADR & Rolling 10-Match ADR")
                        st.line_chart(trend_df[["ADR", "Rolling 10 ADR"]])
                    with t2:
                        st.caption("K/D & Rolling 10-Match K/D")
                        st.line_chart(trend_df[["K/D", "Rolling 10 K/D"]])
                        st.caption("Headshot % & Rolling 10-Match HS%")
                        st.line_chart(trend_df[["HS%", "Rolling 10 HS%"]])

                    st.markdown("### Shot Placement Split (Overall Averages)")
                    s1, s2, s3 = st.columns(3)
                    s1.metric("Headshots", f"{df['HS%'].mean():.1f}%")
                    s2.metric("Bodyshots", f"{df['Body%'].mean():.1f}%")
                    s3.metric("Legshots", f"{df['Leg%'].mean():.1f}%")

                with tab_maps:
                    m_col, a_col = st.columns(2)
                    with m_col:
                        st.markdown("### Map Performance")
                        map_tbl = (
                            df.groupby("Map", as_index=True)
                            .agg(
                                Games=("Result", "count"),
                                Win_Rate=("Result", lambda s: round(float((s == "WIN").mean() * 100), 1)),
                                Avg_ACS=("ACS", "mean"),
                                Avg_KD=("K/D", "mean"),
                                Avg_ADR=("ADR", "mean"),
                                Avg_HS=("HS%", "mean"),
                            )
                            .round(2)
                            .sort_values("Games", ascending=False)
                        )
                        st.dataframe(map_tbl, width="stretch")
                    with a_col:
                        st.markdown("### Agent Performance")
                        agent_tbl = (
                            df.groupby("Agent", as_index=True)
                            .agg(
                                Games=("Result", "count"),
                                Win_Rate=("Result", lambda s: round(float((s == "WIN").mean() * 100), 1)),
                                Avg_ACS=("ACS", "mean"),
                                Avg_KD=("K/D", "mean"),
                                Avg_ADR=("ADR", "mean"),
                                Avg_HS=("HS%", "mean"),
                            )
                            .round(2)
                            .sort_values("Games", ascending=False)
                        )
                        st.dataframe(agent_tbl, width="stretch")

                with tab_log:
                    st.download_button(
                        "Download Full Data as CSV",
                        data=df.to_csv(index=False).encode("utf-8"),
                        file_name=f"{st.session_state['active_player'].replace('#', '_')}_matches.csv",
                        mime="text/csv",
                    )
                    st.dataframe(df.iloc[::-1], width="stretch", hide_index=True)
        except requests.HTTPError as e:
            st.error(f"API error ({e.response.status_code}): check the Riot ID, region, or API key rate limit.")
        except Exception as e:
            st.error(f"Could not load matches: {e}")
else:
    st.info("Enter a Riot Name and Tag in the left sidebar and click **Analyze & Build Report**.")
