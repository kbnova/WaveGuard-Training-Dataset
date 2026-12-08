
import ctypes
import time
from ctypes import wintypes

# Windows WLAN API diagnostic
wlan = ctypes.WinDLL("wlanapi.dll")

class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", ctypes.c_ubyte * 8),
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
    ctypes.POINTER(ctypes.POINTER(WLAN_INTERFACE_INFO_LIST)),
]
wlan.WlanEnumInterfaces.restype = wintypes.DWORD

wlan.WlanScan.argtypes = [
    wintypes.HANDLE,
    ctypes.POINTER(GUID),
    ctypes.c_void_p,
    ctypes.c_void_p,
    ctypes.c_void_p,
]
wlan.WlanScan.restype = wintypes.DWORD

wlan.WlanFreeMemory.argtypes = [ctypes.c_void_p]
wlan.WlanFreeMemory.restype = None

wlan.WlanCloseHandle.argtypes = [
    wintypes.HANDLE,
    ctypes.c_void_p,
]
wlan.WlanCloseHandle.restype = wintypes.DWORD


def main():
    version = wintypes.DWORD()
    handle = wintypes.HANDLE()

    result = wlan.WlanOpenHandle(
        2, None, ctypes.byref(version), ctypes.byref(handle)
    )

    if result != 0:
        print("WlanOpenHandle failed:", result)
        return

    interface_list = ctypes.POINTER(WLAN_INTERFACE_INFO_LIST)()

    try:
        result = wlan.WlanEnumInterfaces(
            handle, None, ctypes.byref(interface_list)
        )

        if result != 0:
            print("WlanEnumInterfaces failed:", result)
            return

        count = interface_list.contents.dwNumberOfItems
        address = ctypes.addressof(interface_list.contents)
        offset = WLAN_INTERFACE_INFO_LIST.InterfaceInfo.offset

        interfaces = ctypes.cast(
            address + offset,
            ctypes.POINTER(WLAN_INTERFACE_INFO),
        )

        selected = None

        for i in range(count):
            print(
                "Adapter:",
                interfaces[i].strInterfaceDescription,
                "| State:",
                interfaces[i].isState,
            )

            if "Intel(R) Wi-Fi 6E AX211" in interfaces[i].strInterfaceDescription:
                selected = interfaces[i]
                break

        if selected is None:
            print("Intel adapter not found.")
            return

        interface_guid = GUID.from_buffer_copy(
    bytes(selected.InterfaceGuid)
)

    finally:
        if interface_list:
            wlan.WlanFreeMemory(
                ctypes.cast(interface_list, ctypes.c_void_p)
            )

    try:
        print("\nStarting six scan requests.")
        print("Eight seconds between requests.\n")

        for number in range(1, 7):
            start = time.monotonic()

            result = wlan.WlanScan(
                handle,
                ctypes.byref(interface_guid),
                None,
                None,
                None,
            )

            elapsed = time.monotonic() - start

            print(
                f"Scan {number}/6 | "
                f"Windows return code: {result} | "
                f"Request duration: {elapsed:.3f}s"
            )

            if number < 6:
                time.sleep(max(0, 8 - elapsed))

    finally:
        wlan.WlanCloseHandle(handle, None)
        print("\nDiagnostic finished. WLAN handle closed.")


if __name__ == "__main__":
    main()
