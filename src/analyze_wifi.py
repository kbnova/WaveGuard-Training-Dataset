import pandas as pd
from pathlib import Path

# ResQSense Wi-Fi Dataset Analysis

DATA_FILE = (
    Path.home()
    / "ResQSense/data/raw/wifi/wifi_rssi.csv"
)


def main():
    if not DATA_FILE.exists():
        print("Dataset not found!")
        return

    df = pd.read_csv(DATA_FILE)

    print("\n========== ResQSense Wi-Fi Analysis ==========\n")

    print("Total observations:", len(df))

    print("\nObservations per adapter:")
    print(df["interface"].value_counts())

    print("\nRSSI statistics:")
    print(df["rssi_dbm"].describe())

    print("\nObservations per access point:")
    print(
        df.groupby(["ssid", "frequency_mhz"])
        ["rssi_dbm"]
        .count()
        .sort_values(ascending=False)
    )

    print("\nAverage RSSI per adapter:")
    print(df.groupby("interface")["rssi_dbm"].mean())

    print("\nMissing values:")
    print(df.isnull().sum())

    print("\n===============================================")


if __name__ == "__main__":
    main()
