from pathlib import Path
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)

SCENARIO_SHEETS = {
    "A_CommDegrade": "scenario_A_comm_degradation_stable_flight.csv",
    "B_CommRoute": "scenario_B_comm_loss_route_deviation.csv",
    "C_Transponder": "scenario_C_transponder_inconsistency.csv",
    "D_Recovery": "scenario_D_temporary_delay_recovery.csv",
    "E_TradDistress": "scenario_E_traditional_distress_baseline.csv",
}

def main():
    workbook_path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "FLARE_Prototype_Definitions_and_Simulated_Data.xlsx"
    if not workbook_path.exists():
        print(f"Workbook not found: {workbook_path}")
        return

    for sheet_name, output_name in SCENARIO_SHEETS.items():
        try:
            df = pd.read_excel(workbook_path, sheet_name=sheet_name)
        except ValueError:
            print(f"Sheet not found, skipped: {sheet_name}")
            continue
        output_path = DATA_DIR / output_name
        df.to_csv(output_path, index=False)
        print(f"Exported {sheet_name} -> {output_path}")

if __name__ == "__main__":
    main()
