from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"

def traditional_trigger(row: pd.Series) -> bool:
    rapid_descent = float(row.get("vertical_speed_fpm", 0)) <= -3000
    abnormal_attitude = str(row.get("attitude_status", "Normal")) != "Normal"
    impact = bool(row.get("impact_flag", False))
    return rapid_descent or abnormal_attitude or impact

def readiness_from_score(score: float, flare_trigger: bool) -> tuple[str, str]:
    if flare_trigger:
        return "Triggered", "Send FLARE Readiness Packet and escalate to response coordination."
    if score < 50:
        return "Response Ready", "Prepare coordination packet; monitor aircraft state continuously."
    if score < 70:
        return "Caution", "Notify operations desk; increase monitoring priority."
    if score < 85:
        return "Watch", "Increase monitoring; verify communication continuity."
    return "Normal", "Routine monitoring."

def analyse_row(row: pd.Series, previous_score: float, consecutive_missing: int) -> tuple:
    active = []
    reasons = []
    penalty = 0

    message_received = bool(row.get("message_received", True))
    message_delay = float(row.get("message_delay_sec", 0))
    transponder = str(row.get("transponder_status", "ON"))
    route_deviation = float(row.get("route_deviation_nm", 0))

    if message_delay > 120 and message_received:
        penalty += 15
        active.append("communication_timing")
        reasons.append("message delay > 120 sec")
    elif message_delay > 90 and message_received:
        penalty += 10
        active.append("communication_timing")
        reasons.append("message delay > 90 sec")

    if not message_received:
        consecutive_missing += 1
        active.append("communication_availability")
        reasons.append("missing communication message")
        if consecutive_missing >= 2:
            penalty += 30
            reasons.append("two or more consecutive missing messages")
        else:
            penalty += 15
    else:
        consecutive_missing = 0

    if transponder == "INTERMITTENT":
        penalty += 15
        active.append("transponder_inconsistency")
        reasons.append("transponder intermittent")
    elif transponder == "OFF":
        penalty += 25
        active.append("transponder_inconsistency")
        reasons.append("transponder unexpectedly OFF")

    if route_deviation > 10:
        penalty += 25
        active.append("route_mismatch")
        reasons.append("route deviation > 10 NM")
    elif route_deviation > 5:
        penalty += 15
        active.append("route_mismatch")
        reasons.append("route deviation > 5 NM")

    has_comm_anomaly = any(cat in active for cat in ["communication_timing", "communication_availability", "transponder_inconsistency"])
    has_route_anomaly = "route_mismatch" in active
    if has_comm_anomaly and has_route_anomaly:
        penalty += 15
        reasons.append("communication anomaly combined with route mismatch")

    if traditional_trigger(row):
        active.append("physical_distress")
        reasons.append("traditional physical distress condition")

    if penalty == 0:
        reliability_score = min(100, previous_score + 8)
    else:
        reliability_score = max(0, previous_score - penalty)

    comm_score = 0 if not has_comm_anomaly else min(100, penalty * 2)
    if route_deviation > 10:
        route_score = 100
    elif route_deviation > 5:
        route_score = 60
    elif route_deviation > 1:
        route_score = 20
    else:
        route_score = 0

    trigger_reason = "; ".join(dict.fromkeys(reasons)) if reasons else "None"
    return reliability_score, active, trigger_reason, comm_score, route_score, consecutive_missing

def process_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    output = df.copy()
    rows = []
    previous_score = 100
    consecutive_missing = 0

    for _, row in output.iterrows():
        reliability, active, reason, comm_score, route_score, consecutive_missing = analyse_row(
            row=row,
            previous_score=previous_score,
            consecutive_missing=consecutive_missing,
        )

        non_physical = [cat for cat in active if cat != "physical_distress"]
        persistent_comm_loss = consecutive_missing >= 2
        flare_trigger = reliability < 50 and (len(set(non_physical)) >= 2 or persistent_comm_loss)

        readiness_level, recommended_action = readiness_from_score(reliability, flare_trigger)
        traditional_on = traditional_trigger(row)

        rows.append({
            "comm_anomaly_score": comm_score,
            "route_anomaly_score": route_score,
            "overall_risk_score": max(0, min(100, 100 - reliability)),
            "reliability_score": round(reliability, 1),
            "response_readiness_level": readiness_level,
            "recommended_ground_action": recommended_action,
            "flare_status": readiness_level,
            "trigger_reason": reason,
            "readiness_reason": reason,
            "readiness_packet_sent": bool(flare_trigger),
            "data_burst_sent": bool(flare_trigger),
            "traditional_trigger_status": "ON" if traditional_on else "OFF",
            "flare_trigger_status": "ON" if flare_trigger else "OFF",
            "anomaly_categories": ", ".join(sorted(set(active))) if active else "None",
        })

        previous_score = reliability

    return pd.concat([output.reset_index(drop=True), pd.DataFrame(rows)], axis=1)

def process_csv(input_path: Path, output_path: Path | None = None) -> pd.DataFrame:
    df = pd.read_csv(input_path)
    processed = process_dataframe(df)
    if output_path is not None:
        processed.to_csv(output_path, index=False)
    return processed

def demo_all_scenarios() -> None:
    files = sorted(DATA_DIR.glob("scenario_*.csv"))
    if not files:
        print("No scenario CSV files found. Run: python src/generate_data.py")
        return

    for file in files:
        processed = process_csv(file)
        triggered_rows = processed[processed["flare_trigger_status"] == "ON"]
        first_trigger = f"T+{int(triggered_rows.iloc[0]['time_min'])} min" if not triggered_rows.empty else "No FLARE trigger"
        print(f"{file.name}: {first_trigger}")

if __name__ == "__main__":
    demo_all_scenarios()
