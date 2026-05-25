from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)

def base_flight(duration_min: int = 20) -> pd.DataFrame:
    times = list(range(duration_min + 1))
    start_lat, start_lon = 2.745, 101.710
    end_lat, end_lon = 3.105, 102.050
    planned_lat = np.linspace(start_lat, end_lat, len(times))
    planned_lon = np.linspace(start_lon, end_lon, len(times))
    return pd.DataFrame({
        "time_min": times,
        "aircraft_id": ["FLARE-DEMO-01"] * len(times),
        "latitude": planned_lat,
        "longitude": planned_lon,
        "planned_latitude": planned_lat,
        "planned_longitude": planned_lon,
        "altitude_ft": [35000] * len(times),
        "ground_speed_kt": [468] * len(times),
        "heading_deg": [318] * len(times),
        "route_deviation_nm": [0.2] * len(times),
        "vertical_speed_fpm": [0] * len(times),
        "attitude_status": ["Normal"] * len(times),
        "impact_flag": [False] * len(times),
        "message_expected": [True] * len(times),
        "message_received": [True] * len(times),
        "message_delay_sec": [5] * len(times),
        "comm_interval_sec": [60] * len(times),
        "transponder_status": ["ON"] * len(times),
        "comm_channel_status": ["Normal"] * len(times),
        "comm_integrity_status": ["Consistent"] * len(times),
        "health_signal": ["Nominal"] * len(times),
    })

def scenario_A() -> pd.DataFrame:
    df = base_flight()
    for t in range(8, 12):
        idx = df.time_min == t
        df.loc[idx, ["message_delay_sec", "comm_interval_sec"]] = [95, 95]
        df.loc[idx, "comm_channel_status"] = "Delayed"
    for t in range(12, 15):
        idx = df.time_min == t
        df.loc[idx, ["message_delay_sec", "comm_interval_sec"]] = [130, 130]
        df.loc[idx, "comm_channel_status"] = "Delayed"
        df.loc[idx, "health_signal"] = "Comms Irregularity"
    for t in range(15, 18):
        idx = df.time_min == t
        df.loc[idx, "message_received"] = False
        df.loc[idx, ["message_delay_sec", "comm_interval_sec"]] = [999, 999]
        df.loc[idx, "comm_channel_status"] = "Missing"
        df.loc[idx, "comm_integrity_status"] = "Inconsistent"
        df.loc[idx, "health_signal"] = "Comms Degraded"
    return df

def scenario_B() -> pd.DataFrame:
    df = base_flight()
    for t in range(8, 21):
        idx = df.time_min == t
        offset = (t - 7) * 0.006
        df.loc[idx, "latitude"] = df.loc[idx, "planned_latitude"] + offset
        df.loc[idx, "longitude"] = df.loc[idx, "planned_longitude"] - offset
        df.loc[idx, "route_deviation_nm"] = min(14.0, 1.0 + (t - 7) * 1.1)
        df.loc[idx, "heading_deg"] = 325
    for t in range(9, 12):
        idx = df.time_min == t
        df.loc[idx, ["message_delay_sec", "comm_interval_sec"]] = [100, 100]
        df.loc[idx, "comm_channel_status"] = "Delayed"
    for t in range(12, 16):
        idx = df.time_min == t
        df.loc[idx, "message_received"] = False
        df.loc[idx, ["message_delay_sec", "comm_interval_sec"]] = [999, 999]
        df.loc[idx, "comm_channel_status"] = "Missing"
        df.loc[idx, "comm_integrity_status"] = "Inconsistent"
        df.loc[idx, "health_signal"] = "Comms Degraded"
    for t in range(14, 16):
        df.loc[df.time_min == t, "transponder_status"] = "INTERMITTENT"
    for t in range(16, 21):
        idx = df.time_min == t
        df.loc[idx, "transponder_status"] = "OFF"
        df.loc[idx, "health_signal"] = "Comms + Track Integrity Degraded"
    return df

def scenario_C() -> pd.DataFrame:
    df = base_flight()
    for t in range(7, 11):
        idx = df.time_min == t
        df.loc[idx, "transponder_status"] = "INTERMITTENT"
        df.loc[idx, "comm_integrity_status"] = "Inconsistent"
        df.loc[idx, "health_signal"] = "Transponder Irregularity"
    for t in range(11, 14):
        idx = df.time_min == t
        df.loc[idx, "transponder_status"] = "OFF"
        df.loc[idx, "comm_integrity_status"] = "Inconsistent"
        df.loc[idx, "health_signal"] = "Transponder Unavailable"
    return df

def scenario_D() -> pd.DataFrame:
    df = base_flight()
    for t, delay in [(8, 100), (9, 115)]:
        idx = df.time_min == t
        df.loc[idx, ["message_delay_sec", "comm_interval_sec"]] = [delay, delay]
        df.loc[idx, "comm_channel_status"] = "Delayed"
        df.loc[idx, "health_signal"] = "Temporary Delay"
    return df

def scenario_E() -> pd.DataFrame:
    df = base_flight()
    for t in range(10, 14):
        idx = df.time_min == t
        df.loc[idx, "vertical_speed_fpm"] = -5500
        df.loc[idx, "attitude_status"] = "Abnormal"
        df.loc[idx, "altitude_ft"] = 35000 - (t - 9) * 5500
        df.loc[idx, "health_signal"] = "Physical Distress"
    return df

def write_scenario(df: pd.DataFrame, filename: str) -> None:
    path = DATA_DIR / filename
    df.to_csv(path, index=False)
    print(f"Saved {path}")

def main():
    write_scenario(scenario_A(), "scenario_A_comm_degradation_stable_flight.csv")
    write_scenario(scenario_B(), "scenario_B_comm_loss_route_deviation.csv")
    write_scenario(scenario_C(), "scenario_C_transponder_inconsistency.csv")
    write_scenario(scenario_D(), "scenario_D_temporary_delay_recovery.csv")
    write_scenario(scenario_E(), "scenario_E_traditional_distress_baseline.csv")

if __name__ == "__main__":
    main()
