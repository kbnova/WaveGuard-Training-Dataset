import csv
import re
import time
import uuid
import subprocess
from pathlib import Path
from datetime import datetime

INTERFACES = ["wlp45s0", "wlx00ada730f850"]
DURATION = 120
OUTPUT = Path.home() / "ResQSense/data/raw/wifi/labelled_experiments.csv"

CONDITIONS = {
    "1": "person_stationary",
    "2": "person_moving",
    "3": "empty_room"
}


def scan_wifi(interface, remaining):
    try:
        result = subprocess.run(
            ["sudo", "-n", "iw", "dev", interface, "scan"],
            capture_output=True,
            text=True,
            timeout=max(0.1, remaining)
        )
    except subprocess.TimeoutExpired:
        return []

    if result.returncode != 0:
        print(f"Scan unavailable on {interface}")
        return []

    observations = []
    current = None

    for line in result.stdout.splitlines():
        line = line.strip()

        if line.startswith("BSS "):
            if current and current["rssi_dbm"] != "":
                observations.append(current)
            current = {
                "bssid": line.split()[1].split("(")[0],
                "ssid": "",
                "frequency_mhz": "",
                "rssi_dbm": ""
            }
        elif current is not None:
            if line.startswith("SSID:"):
                current["ssid"] = line.replace("SSID:", "", 1).strip()
            elif line.startswith("freq:"):
                current["frequency_mhz"] = line.replace("freq:", "", 1).strip()
            elif line.startswith("signal:"):
                match = re.search(r"-?\d+(?:\.\d+)?", line)
                if match:
                    current["rssi_dbm"] = match.group()

    if current and current["rssi_dbm"] != "":
        observations.append(current)

    return observations


def main():
    print("\n=== ResQSense Experiment Logger ===")
    print("1. Person stationary")
    print("2. Person moving")
    print("3. Empty room")

    choice = input("\nSelect experiment (1/2/3): ").strip()

    if choice not in CONDITIONS:
        print("Invalid selection.")
        return

    condition = CONDITIONS[choice]
    session_id = str(uuid.uuid4())[:8]

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    file_exists = OUTPUT.exists() and OUTPUT.stat().st_size > 0

    with OUTPUT.open("a", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=[
            "timestamp", "session_id", "condition", "interface",
            "bssid", "ssid", "frequency_mhz", "rssi_dbm"
        ])

        if not file_exists:
            writer.writeheader()

        print(f"\nCondition: {condition}")
        print("Keep the laptop and adapters in fixed positions.")
        print("Recording starts in 5 seconds...")
        time.sleep(5)

        start_time = time.monotonic()
        end_time = start_time + DURATION

        print("\nRecording started. Automatic stop in 120 seconds.")

        try:
            while time.monotonic() < end_time:
                for interface in INTERFACES:
                    remaining = end_time - time.monotonic()
                    if remaining <= 0:
                        break

                    observations = scan_wifi(interface, remaining)
                    timestamp = datetime.now().astimezone().isoformat()

                    for observation in observations:
                        writer.writerow({
                            "timestamp": timestamp,
                            "session_id": session_id,
                            "condition": condition,
                            "interface": interface,
                            **observation
                        })

                    file.flush()

                remaining = end_time - time.monotonic()
                if remaining > 0:
                    time.sleep(min(2, remaining))

        except KeyboardInterrupt:
            print("\nExperiment manually interrupted.")

    elapsed = time.monotonic() - start_time
    print(f"\nExperiment finished. Elapsed: {elapsed:.1f} seconds.")
    print(f"Session ID: {session_id}")
    print(f"Data saved to: {OUTPUT}")


if __name__ == "__main__":
    main()