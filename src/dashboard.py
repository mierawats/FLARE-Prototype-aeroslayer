from pathlib import Path
import sys
import time
import pandas as pd
import streamlit as st
import plotly.graph_objects as go

SRC_DIR = Path(__file__).resolve().parent
ROOT = SRC_DIR.parents[0]
DATA_DIR = ROOT / "data"
if str(SRC_DIR) not in sys.path:
    sys.path.append(str(SRC_DIR))

from flare_detection import process_dataframe
from packet_generator import generate_first_packet, generate_second_packet, packet_to_json

st.set_page_config(
    page_title="FLARE Prototype - aeroslayer",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
.block-container {
    padding-top: 2.4rem !important;
    padding-bottom: 2rem;
    max-width: 1550px;
}
.hero-card {
    background: radial-gradient(circle at top left, rgba(96,165,250,0.16), rgba(255,255,255,0.025) 45%);
    border: 1px solid rgba(255,255,255,0.10);
    border-radius: 22px;
    padding: 1.05rem 1.2rem;
    margin-bottom: 1rem;
}
.main-title {
    font-size: 2.3rem;
    font-weight: 850;
    line-height: 1.08;
    margin-bottom: 0.2rem;
}
.subtitle {
    font-size: 1rem;
    color: #A9B4C2;
}
.metric-card {
    background: linear-gradient(180deg, rgba(255,255,255,0.060), rgba(255,255,255,0.025));
    border: 1px solid rgba(255,255,255,0.085);
    border-radius: 18px;
    padding: 0.95rem;
    min-height: 112px;
}
.metric-label {
    font-size: 0.83rem;
    color: #A9B4C2;
    margin-bottom: 0.35rem;
}
.metric-value {
    font-size: 1.55rem;
    font-weight: 780;
}
.metric-sub {
    font-size: 0.80rem;
    color: #A9B4C2;
    margin-top: 0.35rem;
}
.status-normal { color: #34D399; }
.status-watch { color: #FBBF24; }
.status-caution { color: #FB923C; }
.status-ready, .status-triggered { color: #F87171; }
@keyframes flarePulse {
    0% { box-shadow: 0 0 0 0 rgba(248,113,113,0.45); }
    70% { box-shadow: 0 0 0 12px rgba(248,113,113,0); }
    100% { box-shadow: 0 0 0 0 rgba(248,113,113,0); }
}
.pulse-trigger { animation: flarePulse 1.6s infinite; }
.event-card {
    border-radius: 16px;
    padding: 0.85rem;
    margin: 0.8rem 0 1.0rem 0;
    background: rgba(255,255,255,0.045);
    border: 1px solid rgba(255,255,255,0.10);
    border-left: 5px solid #34D399;
}
.event-watch { border-left-color: #FBBF24; background: rgba(251,191,36,0.08); }
.event-caution { border-left-color: #FB923C; background: rgba(251,146,60,0.08); }
.event-triggered, .event-ready { border-left-color: #F87171; background: rgba(248,113,113,0.10); }
.small-muted { color: #A9B4C2; font-size: 0.87rem; }
.scenario-card {
    background: rgba(255,255,255,0.035);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 18px;
    padding: 1rem;
    margin-bottom: 1rem;
}
.scenario-tag {
    display: inline-block;
    border-radius: 999px;
    padding: 0.25rem 0.65rem;
    font-size: 0.78rem;
    font-weight: 700;
    background: rgba(96,165,250,0.16);
    color: #93C5FD;
    margin-bottom: 0.55rem;
}
.comparison-box {
    border-radius: 16px;
    padding: 0.95rem;
    border: 1px solid rgba(255,255,255,0.095);
    background: rgba(255,255,255,0.035);
    margin-bottom: 1rem;
}
.comparison-title {
    color: #A9B4C2;
    font-size: 0.82rem;
    margin-bottom: 0.35rem;
}
.comparison-big {
    font-size: 1.55rem;
    font-weight: 800;
}
</style>
""", unsafe_allow_html=True)

def scenario_info(selected_name: str) -> dict:
    if "scenario_A" in selected_name:
        return {
            "label": "Scenario A",
            "title": "Communication Degradation During Stable Flight",
            "what": "The aircraft remains physically stable, but communication messages become delayed and then missing.",
            "why": "Shows FLARE detecting communication reliability degradation before a traditional physical distress trigger activates.",
            "expected": "Traditional trigger OFF · FLARE trigger ON after persistent communication loss.",
        }
    if "scenario_B" in selected_name:
        return {
            "label": "Scenario B",
            "title": "Communication Loss + Gradual Route Deviation",
            "what": "The aircraft gradually deviates from the planned route while communication reliability degrades.",
            "why": "Strongest demo because multiple weak indicators combine into a stronger response-readiness concern.",
            "expected": "Traditional trigger OFF · FLARE trigger ON earlier due to combined anomaly.",
        }
    if "scenario_D" in selected_name:
        return {
            "label": "Scenario D",
            "title": "Temporary Communication Delay / False Positive Check",
            "what": "A short communication delay appears, then communication returns to normal.",
            "why": "Shows false-positive control: FLARE does not trigger from a temporary minor irregularity.",
            "expected": "Temporary Watch status · No FLARE Readiness Packet.",
        }
    if "scenario_C" in selected_name:
        return {
            "label": "Scenario C",
            "title": "Transponder Inconsistency Without Physical Distress",
            "what": "Aircraft remains physically stable, but transponder state becomes intermittent or OFF.",
            "why": "Shows communication-state inconsistency without instantly overreacting.",
            "expected": "Watch/Caution possible · FLARE may remain OFF unless combined with stronger anomalies.",
        }
    return {
        "label": "Scenario E",
        "title": "Traditional Distress Case / Baseline Comparison",
        "what": "Clear physical distress is introduced, such as rapid descent or abnormal attitude.",
        "why": "Shows that FLARE does not conflict with traditional distress logic.",
        "expected": "Traditional trigger ON · FLARE not the main differentiator in this case.",
    }

def status_css(level: str) -> str:
    s = str(level).lower()
    if "trigger" in s:
        return "status-triggered"
    if "response" in s:
        return "status-ready"
    if "caution" in s:
        return "status-caution"
    if "watch" in s:
        return "status-watch"
    return "status-normal"

def event_css(level: str) -> str:
    s = str(level).lower()
    if "trigger" in s:
        return "event-triggered"
    if "response" in s:
        return "event-ready"
    if "caution" in s:
        return "event-caution"
    if "watch" in s:
        return "event-watch"
    return ""

def make_route_plot(df_full: pd.DataFrame, df_now: pd.DataFrame, row: pd.Series, use_map_tiles: bool) -> go.Figure:
    if use_map_tiles:
        fig = go.Figure()
        fig.add_trace(go.Scattermapbox(
            lat=df_full["planned_latitude"], lon=df_full["planned_longitude"],
            mode="lines", name="Planned Route", line=dict(width=3, color="#94A3B8")
        ))
        fig.add_trace(go.Scattermapbox(
            lat=df_now["latitude"], lon=df_now["longitude"],
            mode="lines+markers", name="Aircraft Trail", line=dict(width=4, color="#60A5FA"),
            marker=dict(size=8, color="#60A5FA")
        ))
        fig.add_trace(go.Scattermapbox(
            lat=[row["latitude"]], lon=[row["longitude"]],
            mode="markers", name="Current Aircraft Position",
            marker=dict(size=18, color="#FBBF24")
        ))
        fig.update_layout(mapbox=dict(style="open-street-map", center=dict(lat=float(df_full["latitude"].mean()), lon=float(df_full["longitude"].mean())), zoom=7.2),
                          height=430, margin=dict(l=15,r=15,t=35,b=10), legend=dict(orientation="h"))
        return fig

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df_full["planned_longitude"], y=df_full["planned_latitude"],
        mode="lines", name="Planned Route",
        line=dict(width=3, dash="dash", color="rgba(160,174,192,0.85)")
    ))
    fig.add_trace(go.Scatter(
        x=df_now["longitude"], y=df_now["latitude"],
        mode="lines+markers", name="Aircraft Trail",
        line=dict(width=4, color="#60A5FA"),
        marker=dict(size=7, color="#60A5FA"),
        text=[f"T+{int(t)} min" for t in df_now["time_min"]]
    ))
    fig.add_trace(go.Scatter(
        x=[row["longitude"]], y=[row["latitude"]],
        mode="markers+text", name="Current Aircraft Position",
        marker=dict(size=20, symbol="triangle-up", color="#FBBF24", line=dict(width=2, color="white")),
        text=["✈"], textposition="top center"
    ))
    fig.update_layout(height=430, margin=dict(l=15,r=15,t=35,b=10), xaxis_title="Longitude", yaxis_title="Latitude",
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0))
    return fig

def make_score_plot(df_full: pd.DataFrame, df_now: pd.DataFrame, current_time: int, show_future_reference: bool) -> go.Figure:
    fig = go.Figure()
    if show_future_reference:
        fig.add_trace(go.Scatter(
            x=df_full["time_min"], y=df_full["reliability_score"],
            mode="lines", name="Full Scenario Reference",
            line=dict(width=2, dash="dot", color="rgba(148,163,184,0.35)")
        ))
    fig.add_trace(go.Scatter(
        x=df_now["time_min"], y=df_now["reliability_score"],
        mode="lines+markers", name="Replay up to current time",
        line=dict(width=4, color="#38BDF8"), marker=dict(size=8)
    ))
    fig.add_vline(x=current_time, line_width=2, line_dash="dash", line_color="#FBBF24")
    fig.add_hline(y=85, line_dash="dot", line_color="#34D399", annotation_text="Normal")
    fig.add_hline(y=70, line_dash="dot", line_color="#FBBF24", annotation_text="Watch")
    fig.add_hline(y=50, line_dash="dot", line_color="#F87171", annotation_text="Trigger threshold")
    fig.update_layout(height=430, margin=dict(l=15,r=15,t=35,b=10), xaxis_title="Time (min)", yaxis_title="Reliability Score",
                      yaxis_range=[0,105], xaxis_range=[0, int(df_full["time_min"].max())])
    return fig

def make_gauge(score: float, triggered: bool) -> go.Figure:
    color = "#34D399"
    if score < 50 or triggered:
        color = "#F87171"
    elif score < 70:
        color = "#FB923C"
    elif score < 85:
        color = "#FBBF24"
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        number={"suffix": "/100", "font": {"size": 34}},
        title={"text": "Situational Awareness Reliability", "font": {"size": 15}},
        gauge={
            "axis": {"range": [0,100]},
            "bar": {"color": color, "thickness": 0.28},
            "bgcolor": "rgba(255,255,255,0.04)",
            "steps": [
                {"range":[0,50], "color":"rgba(248,113,113,0.23)"},
                {"range":[50,70], "color":"rgba(251,146,60,0.20)"},
                {"range":[70,85], "color":"rgba(251,191,36,0.20)"},
                {"range":[85,100], "color":"rgba(52,211,153,0.18)"},
            ],
            "threshold": {"line": {"color": "#F87171", "width": 4}, "value": 50}
        }
    ))
    fig.update_layout(height=300, margin=dict(l=15,r=15,t=35,b=5))
    return fig

def build_event_log(df_now: pd.DataFrame) -> pd.DataFrame:
    events = df_now[df_now["readiness_reason"] != "None"][["time_min","readiness_reason","reliability_score","flare_trigger_status"]].tail(8)
    if events.empty:
        return pd.DataFrame([{"time_min": 0, "readiness_reason": "Normal communication behaviour. No anomaly detected.", "reliability_score": 100, "flare_trigger_status": "OFF"}])
    return events

def render_dashboard(df: pd.DataFrame, t: int, use_map_tiles: bool, show_future_reference: bool) -> None:
    df_now = df[df["time_min"] <= t].copy()
    row = df_now.iloc[-1]
    triggered = (df_now["flare_trigger_status"] == "ON").any()
    traditional = (df_now["traditional_trigger_status"] == "ON").any()
    packet = generate_first_packet(df_now)

    first_trigger_rows = df_now[df_now["flare_trigger_status"] == "ON"]
    first_trigger = "Not triggered yet" if first_trigger_rows.empty else f"T+{int(first_trigger_rows.iloc[0]['time_min'])} min"

    st.markdown(f"<div style='display:inline-block;border-radius:999px;padding:0.35rem 0.8rem;background:rgba(56,189,248,0.14);border:1px solid rgba(56,189,248,0.25);color:#7DD3FC;font-weight:750;margin-bottom:0.8rem;'>Live replay active at T+{t} min · map, graph and meter show data up to current time only</div>", unsafe_allow_html=True)

    c1, c2, c3, c4, c5 = st.columns(5)
    cards = [
        ("Current Reliability Status", row["response_readiness_level"], f"At T+{t} min", status_css(row["response_readiness_level"]), triggered),
        ("Reliability Score", f"{float(row['reliability_score']):.0f}/100", "Confidence in situational awareness", "", False),
        ("Traditional Trigger", "ON" if traditional else "OFF", "Physical distress comparator", "status-triggered" if traditional else "", False),
        ("FLARE Trigger Occurred", "ON" if triggered else "OFF", f"First trigger: {first_trigger}", "status-triggered" if triggered else "status-normal", triggered),
        ("FLARE Readiness Packet", "SENT" if packet else "STANDBY", "First burst after trigger", "status-triggered" if packet else "status-watch", bool(packet)),
    ]
    for col, (label, value, sub, css, pulse) in zip([c1,c2,c3,c4,c5], cards):
        col.markdown(f"""
        <div class="metric-card {'pulse-trigger' if pulse else ''}">
            <div class="metric-label">{label}</div>
            <div class="metric-value {css}">{value}</div>
            <div class="metric-sub">{sub}</div>
        </div>
        """, unsafe_allow_html=True)

    comp1, comp2 = st.columns(2)
    comp1.markdown(f"""
    <div class="comparison-box">
        <div class="comparison-title">Traditional physical distress trigger</div>
        <div class="comparison-big {'status-triggered' if traditional else ''}">{'ON' if traditional else 'OFF'}</div>
        <div class="small-muted">Checks rapid descent, abnormal attitude, or impact comparator.</div>
    </div>
    """, unsafe_allow_html=True)
    comp2.markdown(f"""
    <div class="comparison-box {'pulse-trigger' if triggered else ''}">
        <div class="comparison-title">FLARE communication-aware trigger</div>
        <div class="comparison-big {'status-triggered' if triggered else 'status-normal'}">{'ON' if triggered else 'OFF'}</div>
        <div class="small-muted">Responds to communication reliability degradation and abnormal state patterns.</div>
    </div>
    """, unsafe_allow_html=True)

    reason = row["readiness_reason"] if row["readiness_reason"] != "None" else "Normal communication behaviour. No anomaly detected at this time."
    st.markdown(f"""
    <div class="event-card {event_css(row['response_readiness_level'])}">
        <b>Current Event:</b> {reason}<br>
        <span class="small-muted">
        Communication: {row['comm_channel_status']} · Transponder: {row['transponder_status']} ·
        Route deviation: {float(row['route_deviation_nm']):.1f} NM · Message delay: {float(row['message_delay_sec']):.0f} sec ·
        Recommended action: {row['recommended_ground_action']}
        </span>
    </div>
    """, unsafe_allow_html=True)

    left, center, right = st.columns([1.25, 1.15, 0.95])
    with left:
        st.subheader("Live Aircraft Path")
        st.plotly_chart(make_route_plot(df, df_now, row, use_map_tiles), use_container_width=True, key=f"path_{t}_{use_map_tiles}")
    with center:
        st.subheader("Reliability Score Replay")
        st.plotly_chart(make_score_plot(df, df_now, t, show_future_reference), use_container_width=True, key=f"score_{t}_{show_future_reference}")
    with right:
        st.subheader("Reliability Meter")
        st.plotly_chart(make_gauge(float(row["reliability_score"]), triggered), use_container_width=True, key=f"gauge_{t}")

    tab1, tab2, tab3 = st.tabs(["Live Data", "FLARE Packets", "Scenario Data"])
    with tab1:
        d1, d2 = st.columns([1.05, 1.15])
        with d1:
            st.subheader("Communication Snapshot")
            st.dataframe(df_now.tail(6)[["time_min","message_received","message_delay_sec","comm_interval_sec","transponder_status","comm_channel_status","health_signal"]], use_container_width=True, hide_index=True)
        with d2:
            st.subheader("Event Log")
            st.dataframe(build_event_log(df_now), use_container_width=True, hide_index=True)
    with tab2:
        p1, p2 = st.columns(2)
        with p1:
            st.subheader("FLARE Readiness Packet")
            if packet is None:
                st.info("No FLARE Readiness Packet sent yet.")
            else:
                st.success("FLARE READINESS PACKET SENT")
                st.code(packet_to_json(packet), language="json")
        with p2:
            st.subheader("FLARE History Packet")
            second = generate_second_packet(df_now)
            if second is None:
                st.info("History packet not available before trigger.")
            else:
                st.code(packet_to_json(second), language="json")
    with tab3:
        st.subheader("Trigger Explanation")
        st.dataframe(df_now[["time_min","response_readiness_level","reliability_score","traditional_trigger_status","flare_trigger_status","readiness_reason","recommended_ground_action"]], use_container_width=True, hide_index=True)
        if st.session_state.get("show_full_data_tables", False):
            st.subheader("Full Processed Scenario Data")
            st.dataframe(df, use_container_width=True, hide_index=True)

# Session state defaults
if "replay_time" not in st.session_state:
    st.session_state.replay_time = 0
if "autoplay" not in st.session_state:
    st.session_state.autoplay = False
if "last_scenario" not in st.session_state:
    st.session_state.last_scenario = None

st.markdown("""
<div class="hero-card">
    <div class="main-title">FLARE Communication-Aware Reliability Monitor</div>
    <div class="subtitle">Prototype dashboard by <b>aeroslayer</b> · Live scenario replay for communication-aware reliability monitoring. FLARE treats communication behaviour as a sensor for degraded situational awareness.</div>
</div>
""", unsafe_allow_html=True)

scenario_files = sorted(DATA_DIR.glob("scenario_*.csv"))
if not scenario_files:
    st.error("No scenario CSV files found. Run `python src/generate_data.py` first.")
    st.stop()

scenario_names = {file.name: file for file in scenario_files}

with st.sidebar:
    st.header("Scenario")
    selected_name = st.selectbox("Select scenario", list(scenario_names.keys()), index=0)

    if st.session_state.last_scenario != selected_name:
        st.session_state.last_scenario = selected_name
        st.session_state.replay_time = 0
        st.session_state.autoplay = False

raw_df = pd.read_csv(scenario_names[selected_name])
df = process_dataframe(raw_df)
max_time = int(df["time_min"].max())
info = scenario_info(selected_name)

with st.sidebar:
    st.caption("Use Start live replay from T+0 to see map, graph, meter, event log, and packet update in sequence.")

    if st.button("▶ Start live replay from T+0", use_container_width=True):
        st.session_state.replay_time = 0
        st.session_state.autoplay = True
        st.rerun()

    col1, col2, col3 = st.columns(3)
    if col1.button("⏮ Reset", use_container_width=True):
        st.session_state.replay_time = 0
        st.session_state.autoplay = False
        st.rerun()
    if col2.button("◀ Step", use_container_width=True):
        st.session_state.replay_time = max(0, st.session_state.replay_time - 1)
        st.session_state.autoplay = False
        st.rerun()
    if col3.button("Step ▶", use_container_width=True):
        st.session_state.replay_time = min(max_time, st.session_state.replay_time + 1)
        st.session_state.autoplay = False
        st.rerun()

    st.session_state.autoplay = st.toggle("Auto playback", value=st.session_state.autoplay)
    playback_speed = st.slider("Playback speed (seconds per step)", 0.15, 1.5, 0.55, 0.05)

    current_slider = st.slider("Current replay time", 0, max_time, int(st.session_state.replay_time), 1)
    if current_slider != st.session_state.replay_time:
        st.session_state.replay_time = current_slider
        st.session_state.autoplay = False

    st.progress(st.session_state.replay_time / max_time if max_time else 0)
    st.caption(f"Replay position: T+{int(st.session_state.replay_time)} min / T+{max_time} min")

    st.session_state.show_full_data_tables = st.toggle("Show full data tables", value=False)
    use_map_tiles = st.toggle("Use OpenStreetMap visual path", value=False)
    show_future_reference = st.toggle("Show future reference line", value=False)

st.markdown(f"""
<div class="scenario-card">
    <span class="scenario-tag">{info['label']}</span>
    <h3 style="margin: 0 0 0.35rem 0;">{info['title']}</h3>
    <div class="small-muted"><b>What happens:</b> {info['what']}</div>
    <div class="small-muted"><b>Why it matters:</b> {info['why']}</div>
    <div class="small-muted"><b>Expected result:</b> {info['expected']}</div>
</div>
""", unsafe_allow_html=True)

render_dashboard(df, int(st.session_state.replay_time), use_map_tiles, show_future_reference)

if st.session_state.autoplay:
    if st.session_state.replay_time < max_time:
        time.sleep(float(playback_speed))
        st.session_state.replay_time += 1
        st.rerun()
    else:
        st.session_state.autoplay = False
