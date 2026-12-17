import time
import urllib.parse
from datetime import datetime
import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="Valorant 100-Match Analyzer", layout="wide")
st.title("Valorant Match Analyzer & Progress Report")
st.caption("Fetches recent competitive matches, computes deep stats, and tracks improvement over time.")

default_api_key = st.secrets.get("HENRIK_API_KEY", "") if hasattr(st, "secrets") else ""

with st.sidebar:
    st.header("Player Lookup")
    riot_name = st.text_input("Riot Name", value="ese")
    riot_tag = st.text_input("Tag (without #)", value="9770")
    region = st.selectbox("Region", ["ap", "eu", "na", "kr", "latam", "br"], index=0)
    match_count = st.slider("Matches to Analyze", min_value=10, max_value=100, value=30, step=10)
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


@st.cache_data(ttl=300, show_spinner=False)
def fetch_matches_cached(api_key: str, name: str, tag: str, reg: str, total_needed: int) -> pd.DataFrame:
    safe_name = urllib.parse.quote(name.strip())
    safe_tag = urllib.parse.quote(tag.strip().lstrip("#"))
    safe_reg = reg.strip().lower()
    headers = {"Authorization": api_key.strip()}

    batch_size = 10
    rows = []
    seen_ids = set()
    batches = (total_needed + batch_size - 1) // batch_size

    for i in range(batches):
        start_idx = i * batch_size
        url = (
            f"https://api.henrikdev.xyz/valorant/v4/matches/{safe_reg}/pc/"
            f"{safe_name}/{safe_tag}?mode=competitive&size={batch_size}&start={start_idx}"
        )
        res = requests.get(url, headers=headers, timeout=25)

        if res.status_code == 429:
            time.sleep(8)
            res = requests.get(url, headers=headers, timeout=25)

        if res.status_code != 200:
            if i == 0:
                res.raise_for_status()
            break

        matches = res.json().get("data", [])
        if not matches:
            break

        for m in matches:
            mid = m.get("metadata", {}).get("match_id")
            if mid and mid in seen_ids:
                continue
            parsed = parse_match(m, name, tag)
            if parsed:
                if mid:
                    seen_ids.add(mid)
                rows.append(parsed)

        if len(matches) < batch_size:
            break
        if i < batches - 1:
            time.sleep(0.4)

    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.sort_values("Played At", ascending=True).reset_index(drop=True)
        df["Match #"] = range(1, len(df) + 1)
        df["Rolling 10 ACS"] = df["ACS"].rolling(10, min_periods=1).mean().round(0)
        df["Rolling 10 K/D"] = df["K/D"].rolling(10, min_periods=1).mean().round(2)
        df["Rolling 10 ADR"] = df["ADR"].rolling(10, min_periods=1).mean().round(1)
        df["Rolling 10 HS%"] = df["HS%"].rolling(10, min_periods=1).mean().round(1)
    return df


if analyze_btn or "active_player" in st.session_state:
    active_name = riot_name.strip() if analyze_btn else st.session_state.get("active_name", "")
    active_tag = riot_tag.strip().lstrip("#") if analyze_btn else st.session_state.get("active_tag", "")
    active_reg = region if analyze_btn else st.session_state.get("active_reg", "ap")
    active_count = match_count if analyze_btn else st.session_state.get("active_count", 30)
    active_key = api_key_input.strip() if api_key_input.strip() else default_api_key

    if not active_key:
        st.error("Please add your HenrikDev API key in Secrets or in the sidebar.")
    elif not active_name or not active_tag:
        st.error("Please enter both a Riot Name and Tag.")
    else:
        try:
            with st.spinner(f"Loading up to {active_count} competitive matches for {active_name}#{active_tag}..."):
                df = fetch_matches_cached(active_key, active_name, active_tag, active_reg, active_count)

            if df.empty:
                st.warning("No competitive matches found for that Riot ID and region.")
            else:
                st.session_state["active_player"] = f"{active_name}#{active_tag}"
                st.session_state["active_name"] = active_name
                st.session_state["active_tag"] = active_tag
                st.session_state["active_reg"] = active_reg
                st.session_state["active_count"] = active_count

                total = len(df)
                st.subheader(f"Full Analytics for {st.session_state['active_player']} ({total} Matches)")

                tab_prog, tab_trends, tab_maps, tab_log = st.tabs([
                    "Progress Report",
                    "Trends & Mechanics",
                    "Maps & Agents",
                    "Full Match Log",
                ])

                with tab_prog:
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

                    c1, c2, c3, c4 = st.columns(4)
                    c1.metric("Win Rate", f"{r_stats['Win Rate %']:.1f}%", f"{r_stats['Win Rate %'] - e_stats['Win Rate %']:+.1f}% vs early")
                    c2.metric("Average K/D", f"{r_stats['K/D']:.2f}", f"{r_stats['K/D'] - e_stats['K/D']:+.2f} vs early")
                    c3.metric("Average ACS", f"{r_stats['ACS']:.0f}", f"{r_stats['ACS'] - e_stats['ACS']:+.0f} vs early")
                    c4.metric("Headshot %", f"{r_stats['HS%']:.1f}%", f"{r_stats['HS%'] - e_stats['HS%']:+.1f}% vs early")

                    c5, c6, c7, c8 = st.columns(4)
                    c5.metric("Average ADR", f"{r_stats['ADR']:.1f}", f"{r_stats['ADR'] - e_stats['ADR']:+.1f} vs early")
                    c6.metric("Damage Δ / Round", f"{r_stats['Dmg Delta/R']:+.1f}", f"{r_stats['Dmg Delta/R'] - e_stats['Dmg Delta/R']:+.1f} vs early")
                    c7.metric("Deaths / Round", f"{r_stats['Deaths/R']:.2f}", f"{r_stats['Deaths/R'] - e_stats['Deaths/R']:+.2f} vs early", delta_color="inverse")
                    close_games = df[df["Close Game"]]
                    close_wr = float((close_games["Result"] == "WIN").mean() * 100) if not close_games.empty else 0.0
                    c8.metric("Close-Game Win Rate", f"{close_wr:.1f}%", f"{len(close_games)} close games")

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
