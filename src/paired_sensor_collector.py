import csv
import time
from datetime import datetime
from pathlib import Path

import wifi_collector as w


PROJECT_DIR = Path(__file__).resolve().parent.parent

OUTPUT_FILE = PROJECT_DIR / "data" / "raw" / "paired_sensor_data.csv"

LABELS = {
    "1": "empty_room",
    "2": "person_stationary",
    "3": "person_moving",
}

CSV_FIELDS = [
    "timestamp",
    "condition",
    "wifi_observation_count",
    "wifi_average_rssi",
    "wifi_minimum_rssi",
    "wifi_maximum_rssi",
    "ble_device_count",
    "ble_average_rssi",
    "ble_minimum_rssi",
    "ble_maximum_rssi",
]


def save_row(row):
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    exists = OUTPUT_FILE.exists() and OUTPUT_FILE.stat().st_size > 0

    if exists:
        with OUTPUT_FILE.open("r", newline="", encoding="utf-8") as file:
            existing_header = next(csv.reader(file), [])

        if existing_header != CSV_FIELDS:
            raise RuntimeError(
                "Existing CSV header differs from expected columns. "
                "No data was written. Please share the existing header."
            )

    with OUTPUT_FILE.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)

        if not exists:
            writer.writeheader()

        writer.writerow(row)


def scan_wifi(handle, interface_guid):
    values = []
    scan_count = w.SCANS_PER_WINDOW

    print(f"\nStarting {scan_count} Wi-Fi scans...")

    for number in range(1, scan_count + 1):
        print(f"\nScan {number}/{scan_count}")

        try:
            observations = w.scan_access_points(handle, interface_guid)

            readings = [
                item["rssi_dbm"]
                for item in observations
                if item.get("rssi_dbm") is not None
            ]

            values.extend(readings)
            print(f"Access points detected: {len(readings)}")
            print(f"Total readings: {len(values)}")

        except Exception as error:
            print(f"Scan failed: {error}")

        if number < scan_count:
            time.sleep(w.SCAN_INTERVAL_SECONDS)

    if not values:
        raise RuntimeError("No valid Wi-Fi readings. Window not saved.")

    return values


def collect_window(handle, interface_guid, condition):
    print("\n================================")
    print("PAIRED SENSOR COLLECTOR")
    print("================================")
    print(f"Condition: {condition}")

    timestamp = datetime.now().astimezone().isoformat()

    wifi_values = scan_wifi(handle, interface_guid)

    # BLE is unavailable on this Windows installation.
    # Blank values are intentional; they are not zero readings.
    row = {
        "timestamp": timestamp,
        "condition": condition,
        "wifi_observation_count": len(wifi_values),
        "wifi_average_rssi": sum(wifi_values) / len(wifi_values),
        "wifi_minimum_rssi": min(wifi_values),
        "wifi_maximum_rssi": max(wifi_values),
        "ble_device_count": "",
        "ble_average_rssi": "",
        "ble_minimum_rssi": "",
        "ble_maximum_rssi": "",
    }

    save_row(row)

    print("\n========== SAVED ==========")
    print(f"Wi-Fi observations: {len(wifi_values)}")
    print(f"Average RSSI: {row['wifi_average_rssi']:.2f} dBm")
    print("Bluetooth: unavailable")
    print(f"File: {OUTPUT_FILE}")


def main():
    print("RESQSENSE PAIRED SENSOR COLLECTOR")
    print("--------------------------------")
    print("1 - Empty room")
    print("2 - Person stationary")
    print("3 - Person moving")
    print("q - Quit")

    handle = None

    try:
        handle = w.open_wlan()
        interface_guid = w.get_wifi_interface(handle)

        while True:
            choice = input("\nCondition: ").strip().lower()

            if choice == "q":
                break

            if choice not in LABELS:
                print("Invalid choice.")
                continue

            try:
                collect_window(
                    handle,
                    interface_guid,
                    LABELS[choice],
                )
            except Exception as error:
                print(f"\nWindow not saved: {error}")

    except KeyboardInterrupt:
        print("\nCollection stopped.")

    except Exception as error:
        print(f"\nCollector error: {error}")

    finally:
        if handle is not None:
            w.wlan.WlanCloseHandle(handle, None)

        print("\nCollector closed.")


if __name__ == "__main__":
    main()


