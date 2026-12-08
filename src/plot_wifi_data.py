from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data/processed/wifi_clean.csv"
OUTPUT_DIR = ROOT / "data/processed"
OUTPUT_FILE = OUTPUT_DIR / "rssi_distribution.png"


def main():
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_FILE}")

    df = pd.read_csv(DATA_FILE)

    plt.figure(figsize=(10, 6))

    for condition, group in df.groupby("condition"):
        plt.hist(
            group["rssi_dbm"],
            bins=15,
            alpha=0.5,
            label=condition
        )

    plt.title("ResQSense - Wi-Fi RSSI Distribution")
    plt.xlabel("RSSI (dBm)")
    plt.ylabel("Number of observations")
    plt.legend()
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()

    plt.savefig(OUTPUT_FILE, dpi=150)
    print(f"Graph saved to: {OUTPUT_FILE}")

    plt.show()


if __name__ == "__main__":
    main()