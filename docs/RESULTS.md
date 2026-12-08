# WaveGuard — Preliminary Wi-Fi Movement Baseline

## Experiment

The preliminary prototype collected 636 Wi-Fi RSSI observations across six labelled sessions:
- Three stationary sessions
- Three moving sessions

The observations were divided into 48 windows of 15 seconds:
- 24 stationary windows
- 24 moving windows

## Validation

Leave-One-Session-Out (LOSO) validation was used to evaluate generalization to sessions not included in training.

## Results

| Metric | Result |
|---|---:|
| Window-level accuracy | 47.9% |
| Stationary F1-score | 0.51 |
| Moving F1-score | 0.44 |
| Correctly classified sessions | 2 of 6 |

## Interpretation

The preliminary baseline did not demonstrate reliable movement classification. Its performance was approximately at chance level, indicating that the available Wi-Fi RSSI features and dataset were insufficient for dependable classification.

## Limitations

- This was a small preliminary experiment using ambient Wi-Fi RSSI measurements.
- It does not establish reliable human or victim detection.
- It has not demonstrated detection through walls or rubble.
- Results may vary with the environment, access points, interference, and number of sessions.

Further data collection, controlled experiments, and independent validation are required.

## Research Note

These results represent an earlier experimental baseline, not the performance of the latest WaveGuard dataset or any final model.
