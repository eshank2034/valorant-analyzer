import time
import urllib.parse
from datetime import datetime
import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="your valorant progress", layout="wide")

# Custom dark Valorant-inspired theme + styled Best Map / Best Agent cards
st.markdown(
    """
    <style>
        .stApp {
            background: radial-gradient(circle at top left, #1c2436 0%, #0e131f 55%, #090c14 100%);
            color: #f1f5f9;
        }
        .block-container {
            padding-top: 1.6rem;
        }
        [data-testid="stSidebar"] {
            background-color: #111827;
            border-right: 1px solid rgba(255, 70, 85, 0.25);
        }
        .val-hero-banner {
            background: linear-gradient(120deg, rgba(255, 70, 85, 0.22), rgba(15, 25, 35, 0.88));
            border-left: 4px solid #ff4655;
            border-radius: 10px;
            padding: 14px 18px;
            margin-bottom: 14px;
        }
        .val-theme-card {
            border-radius: 12px;
            padding: 16px 18px;
            border: 1px solid rgba(255, 255, 255, 0.16);
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
            color: #ffffff;
            margin-bottom: 10px;
        }
        .val-theme-card h4 {
            margin: 0 0 6px 0;
            font-size: 0.85rem;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            opacity: 0.9;
        }
        .val-theme-card .val-big {
            font-size: 1.35rem;
            font-weight: 700;
            margin-bottom: 4px;
        }
        .val-theme-card .val-sub {
            font-size: 0.88rem;
            opacity: 0.92;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

MAP_THEMES = {
    "Ascent": ("linear-gradient(135deg, rgba(29, 78, 216, 0.65), rgba(15, 23, 42, 0.92))", "#60a5fa"),
    "Bind": ("linear-gradient(135deg, rgba(194, 65, 12, 0.68), rgba(28, 25, 23, 0.92))", "#fb923c"),
    "Haven": ("linear-gradient(135deg, rgba(21, 128, 61, 0.65), rgba(20, 30, 24, 0.92))", "#4ade80"),
    "Split": ("linear-gradient(135deg, rgba(185, 28, 28, 0.65), rgba(24, 24, 27, 0.92))", "#f87171"),
    "Lotus": ("linear-gradient(135deg, rgba(190, 24, 93, 0.65), rgba(24, 18, 28, 0.92))", "#f472b6"),
    "Sunset": ("linear-gradient(135deg, rgba(217, 119, 6, 0.68), rgba(30, 19, 38, 0.92))", "#fbbf24"),
    "Abyss": ("linear-gradient(135deg, rgba(14, 116, 144, 0.68), rgba(9, 18, 30, 0.94))", "#22d3ee"),
    "Pearl": ("linear-gradient(135deg, rgba(3, 105, 161, 0.65), rgba(12, 24, 38, 0.92))", "#38bdf8"),
    "Icebox": ("linear-gradient(135deg, rgba(2, 132, 199, 0.65), rgba(15, 23, 42, 0.94))", "#7dd3fc"),
    "Breeze": ("linear-gradient(135deg, rgba(13, 148, 136, 0.65), rgba(15, 23, 42, 0.92))", "#2dd4bf"),
    "Fracture": ("linear-gradient(135deg, rgba(126, 34, 206, 0.65), rgba(24, 16, 32, 0.92))", "#c084fc"),
    "Corrode": ("linear-gradient(135deg, rgba(153, 27, 27, 0.68), rgba(23, 23, 23, 0.92))", "#fca5a5"),
}

AGENT_THEMES = {
    "Jett": ("linear-gradient(135deg, rgba(56, 189, 248, 0.55), rgba(15, 23, 42, 0.92))", "#7dd3fc"),
    "Reyna": ("linear-gradient(135deg, rgba(168, 85, 247, 0.62), rgba(24, 12, 36, 0.92))", "#d8b4fe"),
    "Raze": ("linear-gradient(135deg, rgba(249, 115, 22, 0.65), rgba(30, 18, 12, 0.92))", "#fdba74"),
    "Phoenix": ("linear-gradient(135deg, rgba(239, 68, 68, 0.65), rgba(28, 15, 15, 0.92))", "#fca5a5"),
    "Clove": ("linear-gradient(135deg, rgba(217, 70, 239, 0.58), rgba(26, 16, 36, 0.92))", "#f0abfc"),
    "Omen": ("linear-gradient(135deg, rgba(79, 70, 229, 0.62), rgba(15, 18, 38, 0.94))", "#a5b4fc"),
    "Viper": ("linear-gradient(135deg, rgba(34, 197, 94, 0.60), rgba(12, 28, 18, 0.92))", "#86efac"),
    "Sova": ("linear-gradient(135deg, rgba(37, 99, 235, 0.62), rgba(15, 23, 42, 0.92))", "#93c5fd"),
    "Chamber": ("linear-gradient(135deg, rgba(202, 138, 4, 0.62), rgba(28, 23, 12, 0.92))", "#fde047"),
    "Cypher": ("linear-gradient(135deg, rgba(100, 116, 139, 0.60), rgba(15, 23, 42, 0.92))", "#cbd5e1"),
    "Neon": ("linear-gradient(135deg, rgba(59, 130, 246, 0.65), rgba(10, 22, 46, 0.92))", "#60a5fa"),
    "Yoru": ("linear-gradient(135deg, rgba(29, 78, 216, 0.65), rgba(15, 23, 42, 0.92))", "#818cf8"),
}

DEFAULT_CARD_THEME = ("linear-gradient(135deg, rgba(255, 70, 85, 0.45), rgba(17, 24, 39, 0.94))", "#ff4655")

st.markdown(
    """
    <div class="val-hero-banner">
        <h1 style="margin:0; font-size:2rem; color:#ffffff;">your valorant progress</h1>
        <div style="color:#cbd5e1; margin-top:4px;">
            Up to 100-match competitive analytics, total RR delta, playstyle & weak spot coaching, and player-vs-player comparison.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

default_api_key = st.secrets.get("HENRIK_API_KEY", "") if hasattr(st, "secrets") else ""

with st.sidebar:
    st.header("Primary Player")
    riot_name = st.text_input("Riot Name", value="", placeholder="Enter Riot Name")
    riot_tag = st.text_input("Tag (without #)", value="", placeholder="Enter Tag")
    region = st.selectbox("Region", ["ap", "eu", "na", "kr", "latam", "br"], index=0)
    match_count = st.slider("Matches to Analyze", min_value=10, max_value=100, value=100, step=10)
    api_key_input = st.text_input(
        "HenrikDev API Key",
        value=default_api_key,
        type="password",
        help="Loaded automatically from Streamlit Secrets once deployed.",
    )
    analyze_btn = st.button("Analyze & Build Report", type="primary")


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
    """Fetches RR change per match from HenrikDev v2 MMR history when available."""
    safe_name = urllib.parse.quote(name.strip())
    safe_tag = urllib.parse.quote(tag.strip().lstrip("#"))
    safe_reg = reg.strip().lower()
    headers = {"Authorization": api_key.strip()}
    url = f"https://api.henrikdev.xyz/valorant/v2/mmr-history/{safe_reg}/pc/{safe_name}/{safe_tag}"
    rr_by_match = {}
    try:
        res = requests.get(url, headers=headers, timeout=15)
        if res.status_code == 200:
            payload = res.json().get("data", {})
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
    except Exception:
        pass
    return rr_by_match


@st.cache_data(ttl=300, show_spinner=False)
def fetch_matches_cached(api_key: str, name: str, tag: str, reg: str, total_needed: int):
    safe_name = urllib.parse.quote(name.strip())
    safe_tag = urllib.parse.quote(tag.strip().lstrip("#"))
    safe_reg = reg.strip().lower()
    headers = {"Authorization": api_key.strip()}

    rr_by_match = fetch_rr_map(api_key, name, tag, reg)

    batch_size = 10
    rows = []
    seen_ids = set()
    batches = (total_needed + batch_size - 1) // batch_size
    status_note = ""

    for i in range(batches):
        start_idx = i * batch_size
        url = (
            f"https://api.henrikdev.xyz/valorant/v4/matches/{safe_reg}/pc/"
            f"{safe_name}/{safe_tag}?mode=competitive&size={batch_size}&start={start_idx}"
        )
        res = requests.get(url, headers=headers, timeout=25)

        # Retry once if rate-limited (429) so pagination can reach up to 100 matches
        if res.status_code == 429:
            time.sleep(6)
            res = requests.get(url, headers=headers, timeout=25)
            if res.status_code == 429:
                status_note = (
                    f"Stopped at {len(rows)} matches because the API rate limit was reached during batch {i + 1}."
                )
                break

        if res.status_code != 200:
            if i == 0:
                res.raise_for_status()
            status_note = f"Stopped at {len(rows)} matches (HTTP {res.status_code} on batch {i + 1})."
            break

        matches = res.json().get("data", [])
        if not matches:
            break

        new_in_batch = 0
        for m in matches:
            mid = m.get("metadata", {}).get("match_id")
            if mid and mid in seen_ids:
                continue
            parsed = parse_match(m, name, tag)
            if parsed:
                if mid:
                    seen_ids.add(mid)
                parsed["RR Change"] = rr_by_match.get(mid, None)
                rows.append(parsed)
                new_in_batch += 1

        if new_in_batch == 0 or len(matches) < batch_size:
            break
        if i < batches - 1:
            time.sleep(1.1)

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
        playstyle_desc = "High round-impact fragging and damage output, paired with frequent early or mid-round engagements."
    elif avg_dpr <= 0.65 and avg_kpr >= 0.65:
        playstyle = "Disciplined Anchor / Survival Trader"
        playstyle_desc = "Low deaths per round with steady frag output—you stay alive to hold space, trade, or play post-plant."
    elif avg_hs >= 28.0:
        playstyle = "Precision Aim / Tap-Burst Duels"
        playstyle_desc = "Above-average headshot conversion showing crisp crosshair placement in clean 1v1 aim duels."
    else:
        playstyle = "Balanced / Utility-Support Hybrid"
        playstyle_desc = "Even damage and death pacing across rounds, relying on team trades and multi-round consistency."

    close_df = sub[sub["Close Game"]]
    close_wr = float((close_df["Result"] == "WIN").mean() * 100) if not close_df.empty else None

    if avg_dpr > 0.78 and avg_delta < 0:
        weak_spot = "High Deaths/Round & Negative Damage Trade"
        weak_fix = "Cut unassisted wide peeks and over-aggression when numbers are even; wait for utility or a teammate's contact."
    elif avg_taken > 155:
        weak_spot = "Taking Heavy Damage Per Round"
        weak_fix = "Favor off-angles, jiggle-peeking for info, and disengaging once tagged instead of committing to low-HP spraydowns."
    elif avg_hs < 18.0:
        weak_spot = "Low Headshot Conversion"
        weak_fix = "Keep crosshair at head height before peeking corners and prioritize controlled 2-3 shot bursts over full spray transfers."
    elif close_wr is not None and len(close_df) >= 3 and close_wr < 45.0:
        weak_spot = "Closing Out Tight / Overtime Rounds"
        weak_fix = "Slow down late-game decision-making in 10-10 or overtime situations—play numbers, clock, and crossfires rather than solo hero plays."
    else:
        weak_spot = "Mid-Round Consistency Under Pressure"
        weak_fix = "Review rounds where you die early without a trade and standardize your default defense/attack positioning."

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


def render_themed_card(label: str, info: dict, theme_dict: dict):
    bg_css, accent_hex = theme_dict.get(info["name"], DEFAULT_CARD_THEME)
    st.markdown(
        f"""
        <div class="val-theme-card" style="background: {bg_css}; border-left: 4px solid {accent_hex};">
            <h4>{label}</h4>
            <div class="val-big">{info["name"]}</div>
            <div class="val-sub">{info["wr"]:.0f}% Win Rate · {info["games"]} Matches · {info["acs"]:.0f} Avg ACS</div>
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


if analyze_btn or "active_player" in st.session_state:
    active_name = riot_name.strip() if analyze_btn else st.session_state.get("active_name", "")
    active_tag = riot_tag.strip().lstrip("#") if analyze_btn else st.session_state.get("active_tag", "")
    active_reg = region if analyze_btn else st.session_state.get("active_reg", "ap")
    active_count = match_count if analyze_btn else st.session_state.get("active_count", 100)
    active_key = api_key_input.strip() if api_key_input.strip() else default_api_key

    if not active_key:
        st.error("Please add your HenrikDev API key in Secrets or in the sidebar.")
    elif not active_name or not active_tag:
        st.error("Please enter both a Riot Name and Tag in the sidebar.")
    else:
        try:
            with st.spinner(f"Loading up to {active_count} competitive matches for {active_name}#{active_tag}..."):
                df, status_note = fetch_matches_cached(active_key, active_name, active_tag, active_reg, active_count)

            if df.empty:
                st.warning("No competitive matches found for that Riot ID and region.")
            else:
                st.session_state["active_player"] = f"{active_name}#{active_tag}"
                st.session_state["active_name"] = active_name
                st.session_state["active_tag"] = active_tag
                st.session_state["active_reg"] = active_reg
                st.session_state["active_count"] = active_count

                if status_note:
                    st.warning(status_note)

                total = len(df)
                total_rr, rr_count = compute_total_rr(df)
                rr_display = f"{total_rr:+d} RR" if total_rr is not None else "N/A"
                rr_sub = f"Across {rr_count} tracked matches" if total_rr is not None else "MMR history unavailable"

                st.subheader(f"Full Analytics for {st.session_state['active_player']} ({total} Matches)")

                tab_prog, tab_compare, tab_trends, tab_maps, tab_log = st.tabs([
                    "Progress Report",
                    "Player Comparison",
                    "Trends & Mechanics",
                    "Maps & Agents",
                    "Full Match Log",
                ])

                with tab_prog:
                    profile = classify_playstyle_and_weakspot(df)

                    # Best Map & Best Agent themed cards
                    bm_col, ba_col = st.columns(2)
                    with bm_col:
                        render_themed_card("Best Map Theme", profile["best_map"], MAP_THEMES)
                    with ba_col:
                        render_themed_card("Best Agent Theme", profile["best_agent"], AGENT_THEMES)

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
                    c5.metric("Total RR Gained", rr_display, rr_sub)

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

                with tab_compare:
                    st.markdown("### Player vs. Player Comparison")
                    cp1, cp2, cp3 = st.columns([2, 2, 1])
                    with cp1:
                        opp_name = st.text_input("Compare With Riot Name", value="", placeholder="e.g. rival_name", key="opp_name")
                    with cp2:
                        opp_tag = st.text_input("Compare With Tag (without #)", value="", placeholder="e.g. NA1", key="opp_tag")
                    with cp3:
                        opp_reg = st.selectbox("Region", ["ap", "eu", "na", "kr", "latam", "br"], index=0, key="opp_reg")

                    if st.button("Compare Players"):
                        if not opp_name.strip() or not opp_tag.strip():
                            st.error("Enter both a Riot Name and Tag for the second player.")
                        else:
                            with st.spinner(f"Fetching matches for {opp_name.strip()}#{opp_tag.strip().lstrip('#')}..."):
                                opp_df, _ = fetch_matches_cached(
                                    active_key, opp_name, opp_tag, opp_reg, min(active_count, 50)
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
                                        "Stat": "Net RR Change",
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
