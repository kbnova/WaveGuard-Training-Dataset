from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data/processed/wifi_clean.csv"
OUTPUT_DIR = ROOT / "data/processed"


def main():
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_FILE}")

    df = pd.read_csv(DATA_FILE)

    # Identify access points observed in both conditions
    stationary_aps = set(
        df.loc[df["condition"] == "person_stationary", "ap_id"]
    )

    moving_aps = set(
        df.loc[df["condition"] == "person_moving", "ap_id"]
    )

    common_aps = sorted(stationary_aps.intersection(moving_aps))

    if not common_aps:
        print("No common access points found.")
        return

    print(f"Common access points: {len(common_aps)}")

    # Calculate average RSSI for each AP and condition
    comparison = (
        df[df["ap_id"].isin(common_aps)]
        .groupby(["ap_id", "condition"])["rssi_dbm"]
        .agg(["count", "mean", "std"])
        .round(2)
    )

    print("\n=== Common Access Point Comparison ===")
    print(comparison.to_string())

    # Create comparison chart
    means = (
        df[df["ap_id"].isin(common_aps)]
        .groupby(["ap_id", "condition"])["rssi_dbm"]
        .mean()
        .unstack()
    )

    means.plot(
        kind="bar",
        figsize=(12, 6),
        width=0.8
    )

    plt.title("ResQSense - RSSI Comparison for Common Access Points")
    plt.xlabel("Anonymous Access Point ID")
    plt.ylabel("Average RSSI (dBm)")
    plt.xticks(rotation=45, ha="right")
    plt.legend(title="Condition")
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()

    output_file = OUTPUT_DIR / "common_ap_comparison.png"
    plt.savefig(output_file, dpi=150)

    print(f"\nGraph saved to: {output_file}")

    plt.show()


if __name__ == "__main__":
    main()