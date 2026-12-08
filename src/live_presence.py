from pathlib import Path
import time

import pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression

from wifi_collector import scan_wifi

ROOT = Path(__file__).resolve().parents[1]
FEATURE_FILE = ROOT / "data" / "processed" / "occupancy_features.csv"

INTERFACES = [
    "wlp45s0",
    "wlx00ada730f850",
]

FEATURE_COLUMNS = [
    "mean_rssi",
    "std_rssi",
    "min_rssi",
    "max_rssi",
    "observation_count",
    "unique_aps",
]

WINDOW_SECONDS = 15


def train_model():
    data = pd.read_csv(FEATURE_FILE)

    X = data[FEATURE_COLUMNS]
    y = data["occupied"]

    model = make_pipeline(
        StandardScaler(),
        LogisticRegression(
            class_weight="balanced",
            max_iter=1000,
            random_state=42,
        ),
    )

    model.fit(X, y)
    return model


def extract_features(observations):
    rssi_values = [
        item["rssi_dbm"]
        for item in observations
        if "rssi_dbm" in item
    ]

    if not rssi_values:
        return None

    signal = pd.Series(rssi_values)

    return {
        "mean_rssi": signal.mean(),
        "std_rssi": signal.std() if len(signal) > 1 else 0,
        "min_rssi": signal.min(),
        "max_rssi": signal.max(),
        "observation_count": len(rssi_values),
        "unique_aps": len(
            set(item["bssid"] for item in observations
                if item.get("bssid"))
        ),
    }


def main():
    print("=== ResQSense Live Presence Prototype ===")
    print("Training occupancy model...")

    model = train_model()

    print("Model trained from collected data.")
    print("Live scanning started. Press CTRL+C to stop.\n")

    while True:
        window_start = time.time()
        observations = []

        while time.time() - window_start < WINDOW_SECONDS:
            for interface in INTERFACES:
                readings = scan_wifi(interface)
                observations.extend(readings)

            time.sleep(1)

        features = extract_features(observations)

        print("\n" + "=" * 40)

        if features is None:
            print("STATUS: UNCERTAIN")
            print("No usable Wi-Fi readings in this window.")
            continue

        X_live = pd.DataFrame(
            [features],
            columns=FEATURE_COLUMNS,
        )

        probabilities = model.predict_proba(X_live)[0]
        occupied_index = list(model.classes_).index(1)
        occupied_probability = probabilities[occupied_index]

        print(f"Wi-Fi observations: {features['observation_count']}")
        print(f"Detected APs: {features['unique_aps']}")
        print(f"Occupied probability: {occupied_probability:.2f}")

        if occupied_probability >= 0.60:
            print("STATUS: HUMAN PRESENCE DETECTED")
        elif occupied_probability <= 0.40:
            print("STATUS: NO PRESENCE DETECTED")
        else:
            print("STATUS: UNCERTAIN")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nLive presence detection stopped.")