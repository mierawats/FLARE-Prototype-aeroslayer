from __future__ import annotations
import json
import pandas as pd

def _safe_list(values):
    return [None if pd.isna(v) else v for v in values]

def generate_first_packet(processed_df: pd.DataFrame) -> dict | None:
    triggered = processed_df[processed_df["flare_trigger_status"] == "ON"]
    if triggered.empty:
        return None
    row = triggered.iloc[0]
    return {
        "packet_type": "FLARE_READINESS_PACKET",
        "aircraft_id": row.get("aircraft_id", "FLARE-DEMO-01"),
        "timestamp": f"T+{int(row['time_min'])} min",
        "position": {
            "latitude": round(float(row["latitude"]), 6),
            "longitude": round(float(row["longitude"]), 6),
        },
        "altitude_ft": int(row["altitude_ft"]),
        "ground_speed_kt": int(row["ground_speed_kt"]),
        "heading_deg": int(row["heading_deg"]),
        "situational_awareness_reliability": float(row["reliability_score"]),
        "response_readiness_level": row["response_readiness_level"],
        "recommended_ground_action": row["recommended_ground_action"],
        "health_signal_summary": row.get("health_signal", "Not provided"),
        "readiness_reason": row["readiness_reason"],
        "anomaly_categories": [cat.strip() for cat in str(row["anomaly_categories"]).split(",") if cat.strip() and cat.strip() != "None"],
        "traditional_physical_trigger": row["traditional_trigger_status"],
        "flare_reliability_trigger": row["flare_trigger_status"],
    }

def generate_second_packet(processed_df: pd.DataFrame) -> dict | None:
    triggered = processed_df[processed_df["flare_trigger_status"] == "ON"]
    if triggered.empty:
        return None
    trigger_index = triggered.index[0]
    start = max(0, trigger_index - 4)
    history = processed_df.iloc[start:trigger_index + 1]
    return {
        "packet_type": "FLARE_READINESS_HISTORY_PACKET",
        "aircraft_id": history.iloc[-1].get("aircraft_id", "FLARE-DEMO-01"),
        "timestamp": f"T+{int(history.iloc[-1]['time_min'])} min",
        "last_5_time_min": _safe_list(history["time_min"]),
        "last_5_comm_intervals_sec": _safe_list(history["comm_interval_sec"]),
        "last_5_message_received": _safe_list(history["message_received"]),
        "route_deviation_history_nm": _safe_list(history["route_deviation_nm"]),
        "transponder_history": _safe_list(history["transponder_status"]),
        "health_signal_history": _safe_list(history["health_signal"]),
        "reliability_score_history": _safe_list(history["reliability_score"]),
        "response_readiness_history": _safe_list(history["response_readiness_level"]),
        "final_recommended_ground_action": history.iloc[-1]["recommended_ground_action"],
        "readiness_reason": history.iloc[-1]["readiness_reason"],
    }

def packet_to_json(packet: dict | None) -> str:
    if packet is None:
        return "No FLARE Readiness Packet generated."
    return json.dumps(packet, indent=2)
