import asyncio
import csv
from datetime import datetime, timezone
from pathlib import Path

from bleak import BleakScanner

SCAN_SECONDS = 15

CSV_PATH = Path("data/raw/bluetooth/bluetooth_data.csv")


async def scan_bluetooth():
    print("ResQSense Bluetooth Scan")
    print(f"Scanning for {SCAN_SECONDS} seconds...")

    scanner = BleakScanner()

    await scanner.start()
    await asyncio.sleep(SCAN_SECONDS)
    await scanner.stop()

    device_data = scanner.discovered_devices_and_advertisement_data

    rssi_values = [
        advertisement.rssi
        for _, advertisement in device_data.values()
        if advertisement.rssi is not None
    ]

    device_count = len(rssi_values)

    if rssi_values:
        avg_rssi = sum(rssi_values) / device_count
        min_rssi = min(rssi_values)
        max_rssi = max(rssi_values)
    else:
        avg_rssi = ""
        min_rssi = ""
        max_rssi = ""

    timestamp = datetime.now(timezone.utc).isoformat()

    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    file_exists = CSV_PATH.exists() and CSV_PATH.stat().st_size > 0

    with CSV_PATH.open("a", newline="") as file:
        writer = csv.writer(file)

        if not file_exists:
            writer.writerow([
                "timestamp",
                "scan_seconds",
                "ble_device_count",
                "average_rssi",
                "minimum_rssi",
                "maximum_rssi",
            ])

        writer.writerow([
            timestamp,
            SCAN_SECONDS,
            device_count,
            avg_rssi,
            min_rssi,
            max_rssi,
        ])

    print("\nBluetooth scan complete")
    print(f"BLE devices detected: {device_count}")

    if rssi_values:
        print(f"Average RSSI: {avg_rssi:.1f} dBm")
        print(f"Minimum RSSI: {min_rssi} dBm")
        print(f"Maximum RSSI: {max_rssi} dBm")

    print(f"Saved scan summary to: {CSV_PATH}")


if __name__ == "__main__":
    asyncio.run(scan_bluetooth())