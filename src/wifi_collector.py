
import ctypes
import csv
import hashlib
import statistics
import time
from ctypes import wintypes
from datetime import datetime
from pathlib import Path


# =========================================================
# RESQSENSE WINDOWS WI-FI DATA COLLECTOR
# =========================================================

PROJECT_DIR = Path(__file__).resolve().parent.parent

RAW_FILE = (
    PROJECT_DIR
    / "data"
    / "raw"
    / "wifi"
    / "wifi_bss_observations.csv"
)

FEATURE_FILE = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "wifi_window_features.csv"
)

PREPARATION_SECONDS = 30
WINDOW_SECONDS = 43
SCANS_PER_WINDOW = 6
SCAN_INTERVAL_SECONDS = 8

MAX_BSS_ATTEMPTS = 3
BSS_RETRY_DELAY_SECONDS = 2
BSS_INITIAL_WAIT_SECONDS = 3


# =========================================================
# WINDOWS WLAN API STRUCTURES
# =========================================================

class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]


class DOT11_SSID(ctypes.Structure):
    _fields_ = [
        ("uSSIDLength", wintypes.DWORD),
        ("ucSSID", ctypes.c_ubyte * 32),
    ]


class WLAN_RATE_SET(ctypes.Structure):
    _fields_ = [
        ("uRateSetLength", wintypes.DWORD),
        ("usRateSet", wintypes.WORD * 126),
    ]


class WLAN_BSS_ENTRY(ctypes.Structure):
    _fields_ = [
        ("dot11Ssid", DOT11_SSID),
        ("uPhyId", wintypes.DWORD),
        ("dot11Bssid", ctypes.c_ubyte * 6),
        ("dot11BssType", ctypes.c_int),
        ("dot11BssPhyType", ctypes.c_int),
        ("lRssi", ctypes.c_int),
        ("uLinkQuality", wintypes.DWORD),
        ("bInRegDomain", ctypes.c_ubyte),
        ("usBeaconPeriod", wintypes.WORD),
        ("ullTimestamp", ctypes.c_ulonglong),
        ("ullHostTimestamp", ctypes.c_ulonglong),
        ("usCapabilityInformation", wintypes.WORD),
        ("ulChCenterFrequency", wintypes.DWORD),
        ("wlanRateSet", WLAN_RATE_SET),
        ("ulIeOffset", wintypes.DWORD),
        ("ulIeSize", wintypes.DWORD),
    ]


class WLAN_INTERFACE_INFO(ctypes.Structure):
    _fields_ = [
        ("InterfaceGuid", GUID),
        ("strInterfaceDescription", wintypes.WCHAR * 256),
        ("isState", wintypes.DWORD),
    ]


class WLAN_INTERFACE_INFO_LIST(ctypes.Structure):
    _fields_ = [
        ("dwNumberOfItems", wintypes.DWORD),
        ("dwIndex", wintypes.DWORD),
        ("InterfaceInfo", WLAN_INTERFACE_INFO * 1),
    ]


# =========================================================
# VERIFY WINDOWS ENVIRONMENT
# =========================================================

if ctypes.sizeof(ctypes.c_void_p) != 8:
    raise RuntimeError(
        "This collector requires 64-bit Python."
    )

if ctypes.sizeof(WLAN_BSS_ENTRY) != 360:
    raise RuntimeError(
        "Unexpected WLAN_BSS_ENTRY size: "
        f"{ctypes.sizeof(WLAN_BSS_ENTRY)}"
    )


# =========================================================
# INITIALIZE WINDOWS WLAN API
# =========================================================

wlan = ctypes.WinDLL("wlanapi.dll")

wlan.WlanOpenHandle.argtypes = [
    wintypes.DWORD,
    ctypes.c_void_p,
    ctypes.POINTER(wintypes.DWORD),
    ctypes.POINTER(wintypes.HANDLE),
]
wlan.WlanOpenHandle.restype = wintypes.DWORD

wlan.WlanEnumInterfaces.argtypes = [
    wintypes.HANDLE,
    ctypes.c_void_p,
    ctypes.POINTER(
        ctypes.POINTER(WLAN_INTERFACE_INFO_LIST)
    ),
]
wlan.WlanEnumInterfaces.restype = wintypes.DWORD

wlan.WlanScan.argtypes = [
    wintypes.HANDLE,
    ctypes.POINTER(GUID),
    ctypes.POINTER(DOT11_SSID),
    ctypes.c_void_p,
    ctypes.c_void_p,
]
wlan.WlanScan.restype = wintypes.DWORD

wlan.WlanGetNetworkBssList.argtypes = [
    wintypes.HANDLE,
    ctypes.POINTER(GUID),
    ctypes.POINTER(DOT11_SSID),
    ctypes.c_int,
    wintypes.BOOL,
    ctypes.c_void_p,
    ctypes.POINTER(ctypes.c_void_p),
]
wlan.WlanGetNetworkBssList.restype = wintypes.DWORD

wlan.WlanFreeMemory.argtypes = [
    ctypes.c_void_p
]
wlan.WlanFreeMemory.restype = None

wlan.WlanCloseHandle.argtypes = [
    wintypes.HANDLE,
    ctypes.c_void_p,
]
wlan.WlanCloseHandle.restype = wintypes.DWORD


# =========================================================
# WINDOWS ERROR HANDLING
# =========================================================

def check_error(code, operation):

    if code != 0:
        raise OSError(
            code,
            f"{operation} failed with Windows error {code}"
        )


# =========================================================
# OPEN WLAN HANDLE
# =========================================================

def open_wlan():

    version = wintypes.DWORD()
    handle = wintypes.HANDLE()

    result = wlan.WlanOpenHandle(
        2,
        None,
        ctypes.byref(version),
        ctypes.byref(handle),
    )

    check_error(result, "WlanOpenHandle")

    return handle


# =========================================================
# SELECT WI-FI INTERFACE
# =========================================================

def get_wifi_interface(handle):

    interface_list = (
        ctypes.POINTER(WLAN_INTERFACE_INFO_LIST)()
    )

    result = wlan.WlanEnumInterfaces(
        handle,
        None,
        ctypes.byref(interface_list),
    )

    check_error(result, "WlanEnumInterfaces")

    try:

        count = interface_list.contents.dwNumberOfItems

        if count == 0:
            raise RuntimeError(
                "No Wi-Fi adapter found."
            )

        address = ctypes.addressof(
            interface_list.contents
        )

        offset = (
            WLAN_INTERFACE_INFO_LIST
            .InterfaceInfo.offset
        )

        interfaces = ctypes.cast(
            address + offset,
            ctypes.POINTER(WLAN_INTERFACE_INFO),
        )

        selected = None

        # Interface state 1 means connected.
        for index in range(count):

            if interfaces[index].isState == 1:
                selected = interfaces[index]
                break

        if selected is None:
            selected = interfaces[0]

        print(
            "Wi-Fi adapter:",
            selected.strInterfaceDescription
        )

        return GUID.from_buffer_copy(bytes(selected.InterfaceGuid))

    finally:

        wlan.WlanFreeMemory(
            ctypes.cast(
                interface_list,
                ctypes.c_void_p,
            )
        )


# =========================================================
# SCAN NEARBY ACCESS POINTS
# =========================================================

def scan_access_points(handle, interface_guid):
    """
    Request a Wi-Fi scan and retrieve nearby access points.

    Windows error 170:
        Another scan is already running.

    Windows error 1168:
        Requested BSS information was not found.

    Error 1168 is retried. If all attempts fail, the
    function raises an exception instead of returning
    fabricated or stale measurements as a successful scan.
    """

    result = wlan.WlanScan(
        handle,
        ctypes.byref(interface_guid),
        None,
        None,
        None,
    )

    # 0 = success
    # 170 = scan already in progress
    if result not in (0, 170):
        check_error(result, "WlanScan")

    if result == 170:
        print(
            "Windows reports that a scan is already running."
        )

    # Give Windows time to update its BSS cache.
    time.sleep(BSS_INITIAL_WAIT_SECONDS)

    for attempt in range(
        1,
        MAX_BSS_ATTEMPTS + 1,
    ):

        bss_pointer = ctypes.c_void_p()

        result = wlan.WlanGetNetworkBssList(
            handle,
            ctypes.byref(interface_guid),
            None,
            3,
            False,
            None,
            ctypes.byref(bss_pointer),
        )

        # ERROR_NOT_FOUND: retry the BSS-list request.
        if result == 1168:

            if bss_pointer.value:
                wlan.WlanFreeMemory(bss_pointer)

            if attempt < MAX_BSS_ATTEMPTS:

                print(
                    f"BSS cache not ready "
                    f"({attempt}/{MAX_BSS_ATTEMPTS}). "
                    "Retrying..."
                )

                time.sleep(BSS_RETRY_DELAY_SECONDS)
                continue

            raise OSError(
                1168,
                "WlanGetNetworkBssList failed after "
                f"{MAX_BSS_ATTEMPTS} attempts."
            )

        if result != 0:

            if bss_pointer.value:
                wlan.WlanFreeMemory(bss_pointer)

            check_error(
                result,
                "WlanGetNetworkBssList",
            )

        observations = []

        try:

            if not bss_pointer.value:
                return observations

            # WLAN_BSS_LIST header:
            # DWORD dwTotalSize
            # DWORD dwNumberOfItems

            header = ctypes.cast(
                bss_pointer,
                ctypes.POINTER(wintypes.DWORD * 2),
            ).contents

            total_size = header[0]
            number_of_items = header[1]

            header_size = 8

            expected_size = ctypes.sizeof(
                WLAN_BSS_ENTRY
            )

            if total_size < header_size:
                raise RuntimeError(
                    "Invalid WLAN BSS list: "
                    "total size is smaller than its header."
                )

            available_size = total_size - header_size

            if (
                number_of_items * expected_size
                > available_size
            ):
                raise RuntimeError(
                    "Invalid WLAN BSS list returned by Windows."
                )

            first_entry_address = (
                bss_pointer.value + header_size
            )

            entries = ctypes.cast(
                first_entry_address,
                ctypes.POINTER(WLAN_BSS_ENTRY),
            )

            for index in range(number_of_items):

                entry = entries[index]

                ssid_length = min(
                    entry.dot11Ssid.uSSIDLength,
                    32,
                )

                ssid = bytes(
                    entry.dot11Ssid.ucSSID[:ssid_length]
                ).decode(
                    "utf-8",
                    errors="replace",
                )

                bssid = ":".join(
                    f"{byte:02X}"
                    for byte in entry.dot11Bssid
                )

                # Pseudonymous AP identifier.
                ap_id = hashlib.sha256(
                    bssid.encode("utf-8")
                ).hexdigest()[:12]

                # Windows reports center frequency in kHz.
                frequency_mhz = (
                    entry.ulChCenterFrequency / 1000.0
                )

                if frequency_mhz < 3000:
                    band = "2.4GHz"

                elif frequency_mhz < 5925:
                    band = "5GHz"

                else:
                    band = "6GHz"

                observations.append({
                    "ap_id": ap_id,
                    "bssid": bssid,
                    "ssid": ssid,
                    "rssi_dbm": entry.lRssi,
                    "link_quality": entry.uLinkQuality,
                    "frequency_mhz": frequency_mhz,
                    "band": band,
                    "phy_type": entry.dot11BssPhyType,
                })

            return observations

        finally:

            if bss_pointer.value:
                wlan.WlanFreeMemory(bss_pointer)

    raise RuntimeError(
        "Wi-Fi scanning failed unexpectedly."
    )


# =========================================================
# CSV UTILITIES
# =========================================================

def append_csv(path, row):

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    exists = (
        path.exists()
        and path.stat().st_size > 0
    )

    with path.open(
        "a",
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(row.keys()),
        )

        if not exists:
            writer.writeheader()

        writer.writerow(row)


# =========================================================
# STATISTICS UTILITIES
# =========================================================

def safe_mean(values):

    return (
        statistics.mean(values)
        if values
        else ""
    )


def safe_std(values):

    return (
        statistics.pstdev(values)
        if len(values) > 1
        else 0.0
    )


# =========================================================
# PREPARATION COUNTDOWN
# =========================================================

def preparation_countdown(condition):

    print("\n--------------------------------------")
    print("PREPARATION PERIOD")
    print("--------------------------------------")

    if condition == "empty_room":

        print("Please leave the monitored room.")
        print("Close the door and keep the room empty.")

    elif condition == "person_stationary":

        print("Move to the marked position.")
        print("Stand still throughout collection.")

    elif condition == "person_moving":

        print("Prepare to walk along the marked path.")
        print("Continue moving during collection.")

    print(
        f"\nCollection begins in "
        f"{PREPARATION_SECONDS} seconds."
    )

    for remaining in range(
        PREPARATION_SECONDS,
        0,
        -1,
    ):

        print(
            f"\rStarting in {remaining:02d} seconds...",
            end="",
            flush=True,
        )

        time.sleep(1)

    print("\nCollection starting now!")


# =========================================================
# COLLECT ONE APPROXIMATELY 43-SECOND WINDOW
# =========================================================

def collect_window(
    handle,
    interface_guid,
    session_id,
    window_number,
    condition,
    participant_id,
    environment_id,
    distance_m,
):

    print("\n======================================")
    print(f"COLLECTING WINDOW {window_number}")
    print(f"Condition: {condition}")
    print("Duration: approximately 43 seconds")
    print("======================================")

    window_start = (
        datetime.now().astimezone().isoformat()
    )

    all_rssi = []
    ap_counts = []

    scan_means = []
    scan_maxima = []
    scan_minima = []
    scan_stds = []

    # Buffer raw rows until the complete window is valid.
    buffered_raw_rows = []

    scans_completed = 0

    for scan_number in range(
        1,
        SCANS_PER_WINDOW + 1,
    ):

        scan_start = time.monotonic()

        try:

            observations = scan_access_points(
                handle,
                interface_guid,
            )

        except Exception as error:

            print("\nWINDOW REJECTED")

            print(
                f"Scan {scan_number}/{SCANS_PER_WINDOW} failed:"
            )

            print(
                type(error).__name__,
                error,
            )

            print(
                "No raw observations or feature row saved."
            )

            return False

        timestamp = (
            datetime.now().astimezone().isoformat()
        )

        rssi_values = [
            item["rssi_dbm"]
            for item in observations
        ]

        scans_completed += 1

        ap_counts.append(
            len(observations)
        )

        all_rssi.extend(rssi_values)

        if rssi_values:

            scan_means.append(
                statistics.mean(rssi_values)
            )

            scan_maxima.append(
                max(rssi_values)
            )

            scan_minima.append(
                min(rssi_values)
            )

            scan_stds.append(
                safe_std(rssi_values)
            )

        for item in observations:

            raw_row = {
                "timestamp": timestamp,
                "session_id": session_id,
                "window_number": window_number,
                "scan_number": scan_number,
                "condition": condition,
                "participant_id": participant_id,
                "environment_id": environment_id,
                "distance_m": distance_m,
                **item,
            }

            buffered_raw_rows.append(raw_row)

        print(
            f"Scan {scan_number}/{SCANS_PER_WINDOW}: "
            f"{len(observations)} access points"
        )

        elapsed = (
            time.monotonic() - scan_start
        )

        if scan_number < SCANS_PER_WINDOW:

            time.sleep(
                max(
                    0,
                    SCAN_INTERVAL_SECONDS - elapsed,
                )
            )

    # -----------------------------------------------------
    # WINDOW VALIDATION
    # -----------------------------------------------------

    if scans_completed != SCANS_PER_WINDOW:

        print("\nWINDOW REJECTED")

        print(
            "Not all six scans completed successfully."
        )

        return False

    if not all_rssi:

        print("\nWINDOW REJECTED")

        print(
            "All six scans completed, but zero access "
            "points were detected across the window."
        )

        print(
            "No raw observations or feature row saved."
        )

        return False

    # -----------------------------------------------------
    # FEATURE EXTRACTION
    # -----------------------------------------------------

    window_end = (
        datetime.now().astimezone().isoformat()
    )

    feature_row = {

        "window_start": window_start,
        "window_end": window_end,

        "session_id": session_id,
        "window_number": window_number,

        "condition": condition,
        "participant_id": participant_id,
        "environment_id": environment_id,
        "distance_m": distance_m,

        "scans_completed": scans_completed,

        "ap_count_mean": safe_mean(ap_counts),
        "ap_count_std": safe_std(ap_counts),

        "rssi_mean_dbm": safe_mean(all_rssi),
        "rssi_std_dbm": safe_std(all_rssi),

        "rssi_min_dbm": min(all_rssi),
        "rssi_max_dbm": max(all_rssi),

        "rssi_median_dbm": statistics.median(
            all_rssi
        ),

        "scan_mean_rssi_mean_dbm": safe_mean(
            scan_means
        ),

        "scan_mean_rssi_std_dbm": safe_std(
            scan_means
        ),

        "scan_max_rssi_mean_dbm": safe_mean(
            scan_maxima
        ),

        "scan_min_rssi_mean_dbm": safe_mean(
            scan_minima
        ),

        "scan_rssi_std_mean_dbm": safe_mean(
            scan_stds
        ),

        "total_ap_observations": len(all_rssi),
    }

    # -----------------------------------------------------
    # SAVE ONLY AFTER VALIDATION
    # -----------------------------------------------------

    try:

        for raw_row in buffered_raw_rows:
            append_csv(RAW_FILE, raw_row)

        append_csv(
            FEATURE_FILE,
            feature_row,
        )

    except Exception as error:

        print("\nWINDOW SAVE FAILED")

        print(
            type(error).__name__,
            error,
        )

        print(
            "Check the CSV files before continuing."
        )

        return False

    print("\nWINDOW SAVED SUCCESSFULLY")

    print(
        "Successful scans:",
        scans_completed,
    )

    print(
        "Access point observations:",
        len(all_rssi),
    )

    print(
        "Mean RSSI:",
        round(statistics.mean(all_rssi), 2),
        "dBm",
    )

    return True


# =========================================================
# MAIN PROGRAM
# =========================================================

def main():

    print(
        "\n===== ResQSense Windows Wi-Fi Data Collector ====="
    )

    print("1. Empty room")
    print("2. Person stationary")
    print("3. Person moving")

    choices = {
        "1": "empty_room",
        "2": "person_stationary",
        "3": "person_moving",
    }

    choice = input(
        "\nSelect condition (1/2/3): "
    ).strip()

    if choice not in choices:

        print("Invalid selection.")
        return

    condition = choices[choice]

    participant_id = input(
        "Participant ID (example P01, P00 for empty): "
    ).strip()

    if not participant_id:

        print("Participant ID cannot be empty.")
        return

    environment_id = input(
        "Environment ID (example ROOM01): "
    ).strip()

    if not environment_id:

        print("Environment ID cannot be empty.")
        return

    distance_m = input(
        "Person-to-router distance in metres "
        "(enter 0 for empty room): "
    ).strip()

    try:

        distance_value = float(distance_m)

        if (
            distance_value < 0
            or not float("-inf") < distance_value < float("inf")
        ):
            raise ValueError

    except ValueError:

        print(
            "Invalid distance. Enter a finite "
            "non-negative number."
        )

        return

    try:

        number_of_windows = int(
            input(
                "Number of approximately 43-second windows: "
            ).strip()
        )

        if number_of_windows < 1:
            raise ValueError

    except ValueError:

        print(
            "Enter a positive whole number."
        )

        return

    session_id = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    handle = None

    successful_windows = 0
    rejected_windows = 0

    try:

        handle = open_wlan()

        interface_guid = get_wifi_interface(
            handle
        )

        print("\nWi-Fi scanning initialized.")

        print("Session ID:", session_id)
        print("Condition:", condition)
        print("Windows requested:", number_of_windows)

        for window_number in range(
            1,
            number_of_windows + 1,
        ):

            input(
                f"\nPrepare window {window_number}. "
                "Press Enter when ready..."
            )

            preparation_countdown(condition)

            window_saved = collect_window(
                handle=handle,
                interface_guid=interface_guid,
                session_id=session_id,
                window_number=window_number,
                condition=condition,
                participant_id=participant_id,
                environment_id=environment_id,
                distance_m=distance_value,
            )

            if not window_saved:

                rejected_windows += 1

                print("\nSESSION STOPPED")

                print(
                    f"Window {window_number} was rejected."
                )

                print(
                    "Investigate the scanning issue "
                    "before collecting another window."
                )

                break

            successful_windows += 1

        print("\n======================================")
        print("COLLECTION SESSION SUMMARY")
        print("======================================")

        print("Session ID:", session_id)
        print("Condition:", condition)

        print(
            "Windows requested:",
            number_of_windows,
        )

        print(
            "Windows successfully saved:",
            successful_windows,
        )

        print(
            "Rejected windows:",
            rejected_windows,
        )

        if successful_windows == number_of_windows:

            print(
                "\nCOLLECTION SESSION COMPLETED"
            )

        else:

            print(
                "\nCOLLECTION SESSION INCOMPLETE"
            )

    except KeyboardInterrupt:

        print(
            "\nCollection interrupted by user."
        )

    except Exception as error:

        print("\nCOLLECTION FAILED")

        print(
            type(error).__name__,
            error,
        )

    finally:

        if handle is not None:

            wlan.WlanCloseHandle(
                handle,
                None,
            )

    print("\nRaw data file:", RAW_FILE)
    print("Feature file:", FEATURE_FILE)


# =========================================================
# PROGRAM ENTRY POINT
# =========================================================

if __name__ == "__main__":
    main()



