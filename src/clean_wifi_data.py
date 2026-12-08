import hashlib
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent

SOURCE = ROOT / "data/raw/wifi/labelled_experiments.csv"
OUTPUT = ROOT / "data/processed/wifi_clean.csv"

REQUIRED = [
    "timestamp", "session_id", "condition", "interface",
    "bssid", "ssid", "frequency_mhz", "rssi_dbm"
]


def make_ap_id(bssid):
    value = str(bssid).strip().lower()
    return "AP_" + hashlib.sha256(value.encode()).hexdigest()[:10]


def main():
    if not SOURCE.exists():
        raise FileNotFoundError(f"Dataset not found: {SOURCE}")

    df = pd.read_csv(SOURCE)

    missing_columns = set(REQUIRED) - set(df.columns)
    if missing_columns:
        raise ValueError(f"Missing columns: {missing_columns}")

    original_count = len(df)

    df["timestamp"] = pd.to_datetime(
        df["timestamp"], errors="coerce", utc=True
    )

    df["rssi_dbm"] = pd.to_numeric(
        df["rssi_dbm"], errors="coerce"
    )

    df["frequency_mhz"] = pd.to_numeric(
        df["frequency_mhz"], errors="coerce"
    )

    df = df.dropna(subset=[
        "timestamp", "session_id", "condition",
        "interface", "bssid", "rssi_dbm",
        "frequency_mhz"
    ])

    df = df[
        df["rssi_dbm"].between(-110, -10)
        & (df["frequency_mhz"] > 0)
    ]

    before_dedup = len(df)
    df = df.drop_duplicates()
    duplicates_removed = before_dedup - len(df)

    # Keep the original data private.
    # Use anonymous AP IDs in the processed dataset.
    df["ap_id"] = df["bssid"].apply(make_ap_id)

    clean = df[[
        "timestamp", "session_id", "condition",
        "interface", "ap_id", "frequency_mhz", "rssi_dbm"
    ]].copy()

    clean = clean.sort_values(
        ["session_id", "timestamp", "interface", "ap_id"]
    )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    clean.to_csv(OUTPUT, index=False)

    print("\n=== ResQSense Data Cleaning Report ===")
    print(f"Original rows: {original_count}")
    print(f"Clean rows: {len(clean)}")
    print(f"Duplicates removed: {duplicates_removed}")
    print(f"Unique access points: {clean['ap_id'].nunique()}")
    print("\nSession counts:")
    print(clean.groupby(["session_id", "condition"]).size())
    print(f"\nSaved to: {OUTPUT}")


if __name__ == "__main__":
    main()