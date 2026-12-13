# Windows USB driver setup — WinUSB

This guide applies to the DJI Mic Hub USB connection path tested with a DJI Mic Mini 2S receiver.

## Important: do not change a working driver

If DJI Mic Hub already discovers the receiver, confirms `DJI Mic Mini 2S`, and displays live state, **do not run Zadig and do not replace any driver**. Driver replacement is only a troubleshooting step when the vendor interface cannot be opened.

## Which interface needs WinUSB?

The receiver is a composite USB device and exposes multiple Windows PnP interfaces. The tested Windows configuration uses:

| Item | Expected value |
|---|---|
| USB vendor ID | `2CA3` |
| USB product ID | `4015` (the application also scans `4115`) |
| Windows PnP interface | `MI_04` |
| Friendly name observed on the test PC | `com.dji.mic` |
| Driver service | `WinUSB` |
| USB interface / alternate setting | `4 / 1` |
| Bulk endpoints | IN `0x84`, OUT `0x04` |

**Only the vendor-control interface `MI_04` is the target.** Do not replace the driver for `Wireless Mic RX` (`MI_01`), HID (`MI_00`), or the parent `USB Composite Device`. Those interfaces serve other receiver functions, including normal audio and HID functions.

WinUSB is a Microsoft-supplied generic USB driver included with supported Windows versions. Zadig is a third-party utility that can bind a selected USB interface to WinUSB. Microsoft background: [WinUSB device](https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/automatic-installation-of-winusb) and [USB class drivers](https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/supported-usb-classes).

## 1. Check the current driver first

Connect and power on the receiver. Open PowerShell and run:

```powershell
$dev = Get-PnpDevice -PresentOnly | Where-Object {
    $_.InstanceId -match '^USB\\VID_2CA3&PID_(4015|4115)&MI_04\\'
} | Select-Object -First 1

if (-not $dev) {
    Write-Host 'The Mini 2S MI_04 interface was not found. Check the USB cable, receiver power and Device Manager.' -ForegroundColor Yellow
} else {
    $dev | Format-List FriendlyName, Status, Class, InstanceId
    Get-PnpDeviceProperty -InstanceId $dev.InstanceId -KeyName `
        DEVPKEY_Device_Service, DEVPKEY_Device_DriverInfPath -ErrorAction SilentlyContinue |
        Format-Table KeyName, Data -AutoSize
}
```

A working test setup showed `com.dji.mic`, status `OK`, and service `WinUSB` for `MI_04`. If the service is already `WinUSB` and DJI Mic Hub connects, stop here; no driver installation is needed.

## 2. Download Zadig from its official site

- Official site: <https://zadig.akeo.ie/>
- Official downloads directory: <https://zadig.akeo.ie/downloads/>

The site lists Zadig 2.9. Download Zadig only from the official site. Zadig is a standalone executable; it is not part of DJI Mic Hub and is not required after the correct binding is installed.

## 3. Bind WinUSB to `MI_04` only

1. Close DJI Mic Hub and other programs that may be using the receiver. Disconnect and reconnect the receiver if Windows has not refreshed its device list.
2. Run Zadig. Approve the Windows administrator prompt if shown.
3. Open **Options → List All Devices**.
4. In the device drop-down, look for the entry matching `com.dji.mic` and USB ID `2CA3:4015` (or `2CA3:4115` if that is the active PID).
5. Confirm that the selected entry is the vendor interface `MI_04`. The exact friendly-name display may vary; use Device Manager / PnP instance information to distinguish it.
6. In the driver selector on the right, choose **WinUSB** (the Microsoft WinUSB driver).
7. If a driver is already present, the button may say **Replace Driver**; otherwise it may say **Install Driver**. Proceed only after rechecking the selected device and interface.
8. Wait for Zadig to report success. Reconnect the receiver. A Windows restart should not normally be necessary, but restart if Windows does not refresh the binding.
9. Run the PowerShell verification from section 1 again. The service for `MI_04` should be `WinUSB`.
10. Launch DJI Mic Hub and check that it confirms the device identity and opens interface 4 / alternate setting 1.

### Do not select these entries

- `Wireless Mic RX` / `MI_01` — receiver audio interface.
- HID entries / `MI_00` — buttons / HID functions.
- The parent `USB Composite Device`.
- Any other DJI device or an entry whose interface cannot be identified as `MI_04`.

Changing the wrong interface can interrupt the receiver's normal Windows audio or HID behavior. If you are not certain which Zadig entry is `MI_04`, cancel and ask for help with the PnP output instead of guessing.

## 4. Verify in DJI Mic Hub

The application log is at `%LOCALAPPDATA%\DJI Mic Hub\logs\app.log`. Successful connection normally includes messages indicating:

- DJI Mic Mini 2S identity confirmed;
- interface 4 / alternate setting 1 acquired;
- Bulk IN `0x84` and OUT `0x04`.

A successful PnP binding alone does not prove that the receiver is communicating. The application must also read valid Mini 2S protocol frames.

## Troubleshooting

- **No `MI_04` entry:** try a known data-capable USB cable and a direct PC port; power on the receiver; check Device Manager. Do not select the parent composite device as a substitute.
- **`MI_04` exists but service is not WinUSB:** inspect the selected interface carefully before considering Zadig.
- **WinUSB is present but the app cannot claim interface 4:** close any other process or WebUSB browser tab holding the interface; then collect `app.log` before changing drivers.
- **Normal audio disappears after driver change:** the wrong interface may have been selected. Restore the original driver binding for `MI_01` / audio through Device Manager or reinstall the appropriate device driver; do not keep experimenting with Zadig selections.

Zadig is licensed separately under GPL-3.0-or-later and is not redistributed with this project. WinUSB is provided by Microsoft as part of Windows.
