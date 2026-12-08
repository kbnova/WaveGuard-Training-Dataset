
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.metrics import accuracy_score, classification_report


ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "data" / "processed" / "wifi_clean.csv"
OUTPUT_FILE = ROOT / "data" / "processed" / "movement_predictions.csv"

WINDOW_SECONDS = 15

LABELS = {
    "person_moving": 1,
    "person_stationary": 0,
}


def load_data():
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_FILE}")

    df = pd.read_csv(DATA_FILE)

    required = {
        "timestamp",
        "session_id",
        "condition",
        "interface",
        "ap_id",
        "rssi_dbm",
    }

    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    df["timestamp"] = pd.to_datetime(
        df["timestamp"], errors="coerce", utc=True
    )
    df["rssi_dbm"] = pd.to_numeric(
        df["rssi_dbm"], errors="coerce"
    )

    df = df.dropna(
        subset=["timestamp", "session_id", "condition", "rssi_dbm"]
    )

    df = df[df["condition"].isin(LABELS)]

    return df


def extract_windows(df):
    rows = []

    for session_id, session in df.groupby("session_id"):
        session = session.sort_values("timestamp").copy()

        condition_values = session["condition"].unique()
        if len(condition_values) != 1:
            print(f"Skipping mixed-label session: {session_id}")
            continue

        label_name = condition_values[0]
        label = LABELS[label_name]

        start_time = session["timestamp"].min()

        elapsed = (
            session["timestamp"] - start_time
        ).dt.total_seconds()

        session["window"] = (
            elapsed // WINDOW_SECONDS
        ).astype(int)

        for window_id, window in session.groupby("window"):
            rssi = window["rssi_dbm"].to_numpy(dtype=float)

            if len(rssi) < 2:
                continue

            features = {
                "session_id": session_id,
                "window_id": int(window_id),
                "condition": label_name,
                "label": label,

                "rssi_mean": np.mean(rssi),
                "rssi_std": np.std(rssi),
                "rssi_min": np.min(rssi),
                "rssi_max": np.max(rssi),
                "rssi_range": np.max(rssi) - np.min(rssi),

                "observation_count": len(rssi),
                "unique_ap_count": window["ap_id"].nunique(),
                "unique_interface_count": window["interface"].nunique(),
            }

            for interface in window["interface"].unique():
                values = window.loc[
                    window["interface"] == interface,
                    "rssi_dbm"
                ].to_numpy(dtype=float)

                name = "internal" if interface == "wlp45s0" else "usb"

                features[f"{name}_mean"] = np.mean(values)
                features[f"{name}_std"] = np.std(values)

            rows.append(features)

    result = pd.DataFrame(rows)

    if result.empty:
        raise ValueError(
            "No usable windows created. Check timestamps and data."
        )

    return result


def run_validation(windows):
    metadata = [
        "session_id",
        "window_id",
        "condition",
        "label",
    ]

    feature_columns = [
        column for column in windows.columns
        if column not in metadata
    ]

    X = windows[feature_columns].replace(
        [np.inf, -np.inf], np.nan
    )

    X = X.fillna(X.median()).fillna(0)

    y = windows["label"].to_numpy()
    groups = windows["session_id"].to_numpy()

    logo = LeaveOneGroupOut()

    predictions = np.full(len(windows), -1, dtype=int)

    print("\n=== Leave-One-Session-Out Validation ===")

    for train_idx, test_idx in logo.split(X, y, groups):
        train_sessions = set(groups[train_idx])
        test_session = groups[test_idx][0]

        if len(np.unique(y[train_idx])) < 2:
            print(f"Skipping fold: {test_session}")
            continue

        model = make_pipeline(
            StandardScaler(),
            LogisticRegression(
                max_iter=1000,
                class_weight="balanced",
                random_state=42,
            ),
        )

        model.fit(X.iloc[train_idx], y[train_idx])

        predictions[test_idx] = model.predict(
            X.iloc[test_idx]
        )

        print(
            f"Test session: {test_session} | "
            f"Training sessions: {len(train_sessions)}"
        )

    valid = predictions >= 0

    if not valid.any():
        raise ValueError("No valid validation predictions.")

    actual = y[valid]
    predicted = predictions[valid]

    print("\nWindow-level accuracy:")
    print(f"{accuracy_score(actual, predicted):.3f}")

    print("\nClassification report:")
    print(
        classification_report(
            actual,
            predicted,
            labels=[0, 1],
            target_names=["stationary", "moving"],
            zero_division=0,
        )
    )

    windows = windows.copy()
    windows["predicted_label"] = predictions

    windows["prediction"] = windows["predicted_label"].map({
        0: "person_stationary",
        1: "person_moving",
        -1: "not_evaluated",
    })

    windows.to_csv(OUTPUT_FILE, index=False)

    print(f"\nPredictions saved to: {OUTPUT_FILE}")

    print("\n=== Session-level results ===")

    evaluated = windows[windows["predicted_label"] >= 0]

    for session_id, group in evaluated.groupby("session_id"):
        actual_label = group["label"].iloc[0]
        predicted_label = group["predicted_label"].mode()[0]

        actual_name = (
            "moving" if actual_label == 1 else "stationary"
        )
        predicted_name = (
            "moving" if predicted_label == 1 else "stationary"
        )

        print(
            f"{session_id}: actual={actual_name}, "
            f"estimated={predicted_name}, "
            f"windows={len(group)}"
        )


def main():
    print("ResQSense Movement Baseline")
    print("Experimental classifier - not a rescue detector")

    df = load_data()

    print(f"\nLoaded observations: {len(df)}")
    print(f"Sessions: {df['session_id'].nunique()}")

    windows = extract_windows(df)

    print(f"Created windows: {len(windows)}")
    print("\nWindows per session:")
    print(
        windows.groupby(
            ["session_id", "condition"]
        ).size().to_string()
    )

    run_validation(windows)


if __name__ == "__main__":
    main()
