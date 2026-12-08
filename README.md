# WaveGuard
### Wi-Fi-Based Human Presence and Movement Analysis

WaveGuard is an experimental project that investigates the use of Wi-Fi Received Signal Strength Indicator (RSSI) measurements for analysing environmental changes associated with human presence and movement.

The project collects Wi-Fi signal observations, extracts statistical features, and explores machine-learning approaches for occupancy and movement classification.

**Project category:** Artificial Intelligence, Machine Learning and Wireless Sensing
**Platform:** Windows
**Language:** Python

---

## 1. Project Objectives

- Collect Wi-Fi RSSI measurements from nearby access points.
- Study signal variations under empty-room, stationary-person and moving-person conditions.
- Extract statistical features from collected observations.
- Develop preliminary machine-learning baselines.
- Visualise and analyse experimental measurements.
- Explore the potential of privacy-conscious, device-free sensing.

## 2. System Architecture

The experimental workflow consists of:

1. Wi-Fi data collection using the Windows WLAN API.
2. Experimental labelling and session management.
3. Data cleaning and preprocessing.
4. Window-based feature extraction.
5. Machine-learning model development.
6. Result analysis and visualisation through a dashboard.

## 3. Project Structure

```text
WaveGuard-Training-Dataset/
│
├── dashboard/
│   └── index.html
│
├── data/
│   ├── raw/
│   │   ├── paired_sensor_data.csv
│   │   └── bluetooth/
│   │       └── bluetooth_data.csv
│   │
│   └── processed/
│       ├── wifi_clean.csv
│       ├── wifi_window_features.csv
│       ├── occupancy_features.csv
│       ├── occupancy_predictions.csv
│       ├── movement_predictions.csv
│       ├── common_ap_comparison.png
│       └── rssi_distribution.png
│
├── docs/
│   └── RESULTS.md
│
├── src/
│   ├── wifi_collector.py
│   ├── paired_sensor_collector.py
│   ├── bluetooth_collector.py
│   ├── clean_wifi_data.py
│   ├── analyze_wifi.py
│   ├── compare_common_aps.py
│   ├── experiment_logger.py
│   ├── live_presence.py
│   ├── movement_baseline.py
│   ├── occupancy_baseline.py
│   ├── plot_wifi_data.py
│   └── test_wlan_scan.py
│
├── requirements.txt
├── README.md
└── .gitignore
```

Raw Wi-Fi capture files containing identifiable network information are intentionally excluded from the repository.

## 4. Technologies Used

- Python
- Pandas and NumPy
- Scikit-learn
- Matplotlib
- Windows WLAN Native API
- Bleak (optional Bluetooth component)
- HTML, CSS and JavaScript

## 5. Installation

### Prerequisites

- Windows 10 or Windows 11
- Python 3.10 or later
- A compatible Wi-Fi adapter
- Active Windows WLAN AutoConfig service

### Clone the repository

```powershell
git clone https://github.com/kbnova/WaveGuard-Training-Dataset.git
cd WaveGuard-Training-Dataset
```

### Create a virtual environment

```powershell
python -m venv .venv
```

### Activate the environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 6. Running the Data Collectors

Run commands from the project root directory.

### Wi-Fi data collection

```powershell
python .\src\wifi_collector.py
```

The collector prompts the user to select an experimental condition:

- Empty room
- Person stationary
- Person moving

It also requests participant, environment, distance and collection-window information.

### Paired sensor collection

```powershell
python .\src\paired_sensor_collector.py
```

This collector records aggregated Wi-Fi and Bluetooth-related measurements where available.

Bluetooth measurements should only be interpreted when actual Bluetooth scanning is supported and working.

## 7. Data Processing and Analysis

### Clean Wi-Fi data

```powershell
python .\src\clean_wifi_data.py
```

### Analyse Wi-Fi observations

```powershell
python .\src\analyze_wifi.py
```

### Generate visualisations

```powershell
python .\src\plot_wifi_data.py
```

### Compare common access points

```powershell
python .\src\compare_common_aps.py
```

Check the corresponding script and input dataset before running analysis commands on a new dataset.

## 8. Dashboard

The project includes a browser-based dashboard for visualising processed Wi-Fi measurements.

Start the local server from the repository root:

```powershell
python -m http.server 8000
```

Open the following address in your browser:

http://localhost:8000/dashboard/index.html

The dashboard reads the processed Wi-Fi CSV file from the project directory.

## 9. Preliminary Experimental Results

An earlier experimental baseline used:

- 636 Wi-Fi RSSI observations
- Six labelled sessions
- 48 windows of 15 seconds
- Three stationary sessions
- Three moving sessions

The preliminary Leave-One-Session-Out evaluation reported:

| Metric | Result |
|---|---:|
| Window-level accuracy | 47.9% |
| Stationary F1-score | 0.51 |
| Moving F1-score | 0.44 |
| Correctly classified sessions | 2 of 6 |

These results indicate that the initial model did not achieve reliable movement classification.

See `docs/RESULTS.md` for further details.

**Important:** These are historical preliminary results, not the performance of a final or validated WaveGuard model.

## 10. Limitations

- Current results are experimental and preliminary.
- Wi-Fi RSSI is affected by distance, obstacles, interference and environmental conditions.
- Performance may vary across rooms, access points and hardware.
- Bluetooth collection depends on operating-system and hardware support.
- Reliable through-wall or rubble-based human detection has not been established.
- Further data collection and independent validation are required.

WaveGuard is a research prototype and must not be treated as a validated rescue or life-safety system.

## 11. Privacy and Data Handling

Wi-Fi scans may contain SSIDs, BSSIDs and other network-identifying information.

Raw captures containing these identifiers are excluded from this repository. Original research files should be stored securely.

Only appropriately reviewed and sanitised datasets should be shared publicly.

## 12. Future Scope

- Expand the experimental dataset across different environments.
- Improve data quality and collection consistency.
- Evaluate additional machine-learning models.
- Investigate robust cross-session validation.
- Improve dashboard functionality and real-time visualisation.
- Study the feasibility of privacy-conscious multi-sensor sensing.

## 13. Project Team

Add the verified names and roles of all project members here before publication.

---

**WaveGuard — Exploring Human Presence and Movement Analysis Through Wi-Fi Signal Variations.**
