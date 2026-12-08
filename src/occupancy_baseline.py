from pathlib import Path

import pandas as pd
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report

ROOT = Path(__file__).resolve().parents[1]

DATA_FILE = ROOT / "data" / "processed" / "wifi_clean.csv"
FEATURE_FILE = ROOT / "data" / "processed" / "occupancy_features.csv"
PREDICTION_FILE = ROOT / "data" / "processed" / "occupancy_predictions.csv"

WINDOW_SECONDS = 15

print("=== ResQSense Occupancy Baseline ===")

df = pd.read_csv(DATA_FILE)

df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
df["rssi_dbm"] = pd.to_numeric(df["rssi_dbm"], errors="coerce")

df = df.dropna(
    subset=["timestamp", "session_id", "condition", "rssi_dbm"]
)

# Keep only empty-room and occupied-person recordings
df = df[
    df["condition"].isin(
        ["empty_room", "person_stationary", "person_moving"]
    )
].copy()

df["occupied"] = (
    df["condition"] != "empty_room"
).astype(int)

# Create 15-second windows separately for each session
df["elapsed_seconds"] = (
    df["timestamp"]
    - df.groupby("session_id")["timestamp"].transform("min")
).dt.total_seconds()

df["window"] = (
    df["elapsed_seconds"] // WINDOW_SECONDS
).astype(int)

features = (
    df.groupby(["session_id", "window"])
    .agg(
        mean_rssi=("rssi_dbm", "mean"),
        std_rssi=("rssi_dbm", "std"),
        min_rssi=("rssi_dbm", "min"),
        max_rssi=("rssi_dbm", "max"),
        observation_count=("rssi_dbm", "count"),
        unique_aps=("ap_id", "nunique"),
        occupied=("occupied", "first"),
        condition=("condition", "first"),
    )
    .reset_index()
)

features["std_rssi"] = features["std_rssi"].fillna(0)

features.to_csv(FEATURE_FILE, index=False)

print(f"Total windows: {len(features)}")
print("\nWindow counts:")
print(features["condition"].value_counts())

X = features[
    [
        "mean_rssi",
        "std_rssi",
        "min_rssi",
        "max_rssi",
        "observation_count",
        "unique_aps",
    ]
]

y = features["occupied"]

groups = features["session_id"]

model = make_pipeline(
    StandardScaler(),
    LogisticRegression(
        class_weight="balanced",
        max_iter=1000,
        random_state=42,
    ),
)

logo = LeaveOneGroupOut()

all_predictions = []
all_actual = []
all_indices = []

for train_idx, test_idx in logo.split(X, y, groups):
    X_train = X.iloc[train_idx]
    X_test = X.iloc[test_idx]

    y_train = y.iloc[train_idx]
    y_test = y.iloc[test_idx]

    model.fit(X_train, y_train)
    predictions = model.predict(X_test)

    all_predictions.extend(predictions)
    all_actual.extend(y_test)
    all_indices.extend(test_idx)

print("\nLeave-One-Session-Out validation:")
print(f"Total test windows: {len(all_actual)}")
print(
    f"Accuracy: "
    f"{accuracy_score(all_actual, all_predictions) * 100:.1f}%"
)

print("\nClassification report:")
print(
    classification_report(
        all_actual,
        all_predictions,
        labels=[0, 1],
        target_names=["empty_room", "occupied"],
        zero_division=0,
    )
)

results = features.iloc[all_indices].copy()
results["actual_occupied"] = all_actual
results["predicted_occupied"] = all_predictions

results.to_csv(PREDICTION_FILE, index=False)

print(f"\nFeatures saved: {FEATURE_FILE}")
print(f"Predictions saved: {PREDICTION_FILE}")

print(
    "\nEach test fold contains a complete unseen session. "
    "This is a stronger preliminary evaluation, but only "
    "three sessions per class are available."
)