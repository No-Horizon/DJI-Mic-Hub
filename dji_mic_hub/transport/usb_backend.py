"""PyUSB backend discovery and Mini 2S interface acquisition.

Windows uses the bundled libusb1 library from ``libusb-package`` and the
MI_04 / interface 4 path verified on the target receiver. Linux uses the
system libusb1 library and claims the descriptor interface that actually
exposes the Mini 2S bulk endpoint pair. This distinction matters because the
Windows host-side WinUSB interface number differs from the descriptor tuple
reported by PyUSB on the same composite device.
"""

from __future__ import annotations

import ctypes.util
import os
from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any, Callable

VENDOR_ID = 0x2CA3
PRODUCT_IDS = (0x4015, 0x4115)
WINDOWS_USB_INTERFACE = 4
WINDOWS_USB_ALT_SETTING = 1
# Backward-compatible names retained for the existing Windows protocol tests.
USB_INTERFACE = WINDOWS_USB_INTERFACE
USB_ALT_SETTING = WINDOWS_USB_ALT_SETTING
ENDPOINT_IN = 0x84
ENDPOINT_OUT = 0x04
_DLL_DIRECTORY_HANDLES: list[Any] = []
Diagnostic = Callable[[str], None]


def select_host_interface(
    locations: list[tuple[int, int]], *, platform_name: str | None = None
) -> tuple[int, int]:
    """Select the host-side interface/alternate setting for the bulk pair.

    Windows has a separately verified WinUSB mapping (MI_04 -> interface 4,
    alt 1), even though PyUSB reports the endpoint descriptors under (3, 1).
    On Linux, claim the descriptor tuple that actually owns endpoints 0x84
    and 0x04. Prefer alternate setting 1 when more than one candidate exists.
    """
    host = os.name if platform_name is None else platform_name
    if host == "nt":
        return WINDOWS_USB_INTERFACE, WINDOWS_USB_ALT_SETTING
    if not locations:
        raise ValueError("No Mini 2S bulk endpoint interface was found.")
    return sorted(
        {(int(number), int(alternate)) for number, alternate in locations},
        key=lambda item: (item[1] != 1, item[0], item[1]),
    )[0]


def validate_bulk_endpoints(endpoints: Any) -> dict[int, int]:
    """Return endpoint transfer types after validating the Mini 2S bulk pair."""
    endpoint_types = {
        int(endpoint.bEndpointAddress): int(endpoint.bmAttributes) & 0x03
        for endpoint in endpoints
    }
    missing = {ENDPOINT_IN, ENDPOINT_OUT} - set(endpoint_types)
    if missing:
        missing_text = ", ".join(f"0x{x:02X}" for x in sorted(missing))
        raise RuntimeError(f"Required Mini 2S endpoint(s) not found: {missing_text}")
    non_bulk = {
        address for address in (ENDPOINT_IN, ENDPOINT_OUT)
        if endpoint_types[address] != 0x02
    }
    if non_bulk:
        endpoint_text = ", ".join(f"0x{x:02X}" for x in sorted(non_bulk))
        raise RuntimeError(f"Mini 2S endpoint(s) are not USB Bulk endpoints: {endpoint_text}")
    return endpoint_types


def find_bulk_endpoint_locations(configuration: Any) -> list[tuple[int, int]]:
    """Find descriptor tuples that expose the Mini 2S bulk endpoint pair.

    On the tested Windows Mini 2S composite device, PyUSB reports the 0x84/0x04
    endpoint pair under descriptor tuple (3, 1), while Windows binds WinUSB to
    PnP interface MI_04. Descriptor enumeration and host-side interface
    acquisition are therefore deliberately handled as separate decisions.
    """
    locations: list[tuple[int, int]] = []
    try:
        interface_numbers = sorted({int(item.bInterfaceNumber) for item in configuration})
    except Exception as exc:
        raise RuntimeError(
            "Не удалось перечислить USB interface descriptors: "
            f"{type(exc).__name__}: {exc}"
        ) from exc

    for interface_number in interface_numbers:
        try:
            alternates = sorted({
                int(item.bAlternateSetting)
                for item in configuration
                if int(item.bInterfaceNumber) == interface_number
            })
        except Exception:
            continue
        for alternate in alternates:
            try:
                descriptor = configuration[(interface_number, alternate)]
                validate_bulk_endpoints(descriptor)
            except Exception:
                continue
            locations.append((interface_number, alternate))
    return locations


@dataclass(frozen=True, slots=True)
class UsbDeviceInfo:
    device: Any
    vendor_id: int
    product_id: int
    bus: int | None
    address: int | None
    label: str

    @property
    def stable_id(self) -> str:
        return f"{self.bus if self.bus is not None else '?'}:{self.address if self.address is not None else '?'}"


def _distribution_version(name: str) -> str:
    try:
        return version(name)
    except PackageNotFoundError:
        return "unknown"


def _get_backend() -> tuple[Any, str]:
    """Load a real libusb1 backend and explain which library is in use.

    Windows deliberately uses libusb-package so the portable build can carry
    its own DLL. Linux deliberately prefers the distribution's system libusb,
    which integrates with the host's udev setup and avoids the bundled Linux
    build of libusb-package (which is compiled without udev support).
    """
    try:
        import usb.backend.libusb1
    except ImportError as exc:
        raise RuntimeError(
            "PyUSB is missing. Run setup-linux.sh or setup.ps1 to install the USB dependencies."
        ) from exc

    if os.name == "nt":
        try:
            import libusb_package
        except ImportError as exc:
            raise RuntimeError(
                "The Windows USB backend is missing. Re-run setup.ps1 to install "
                "PyUSB and libusb-package."
            ) from exc

        library_path = libusb_package.get_library_path()
        library_label = str(library_path) if library_path else "libusb-package system lookup"
        if library_path:
            try:
                dll_dir = str(Path(library_path).resolve().parent)
                if hasattr(os, "add_dll_directory"):
                    _DLL_DIRECTORY_HANDLES.append(os.add_dll_directory(dll_dir))
            except (OSError, RuntimeError) as exc:
                raise RuntimeError(f"Could not add the libusb DLL directory: {exc}") from exc
        finder = libusb_package.find_library
    else:
        library_label = ctypes.util.find_library("usb-1.0") or "system libusb-1.0 lookup"
        finder = None

    try:
        backend = usb.backend.libusb1.get_backend(find_library=finder)
    except Exception as exc:
        raise RuntimeError(
            "Could not load the libusb1 backend. "
            f"Library: {library_label}. Cause: {type(exc).__name__}: {exc}"
        ) from exc

    if backend is None:
        if os.name == "nt":
            hint = "Check libusb-1.0.dll in the portable package."
        else:
            hint = "Install the system package libusb-1.0-0 and check the udev permissions."
        raise RuntimeError(
            "PyUSB could not create the libusb1 backend. "
            f"Library: {library_label}. {hint}"
        )

    return backend, library_label


def find_supported_devices(on_diagnostic: Diagnostic | None = None) -> list[UsbDeviceInfo]:
    """Enumerate devices with an explicit libusb1 backend and report diagnostics."""
    try:
        import usb.core
    except ImportError as exc:
        raise RuntimeError(
            "PyUSB is not installed. Run setup-linux.sh or setup.ps1 first."
        ) from exc

    backend, library_label = _get_backend()
    if on_diagnostic:
        on_diagnostic(
            "USB backend ready: PyUSB "
            f"{_distribution_version('pyusb')}; "
            f"libusb provider: {_distribution_version('libusb-package') if os.name == 'nt' else 'system libusb'}; "
            f"library: {library_label}; backend: {type(backend).__name__}."
        )

    try:
        devices_iter = usb.core.find(find_all=True, backend=backend)
        devices = list(devices_iter) if devices_iter is not None else []
    except Exception as exc:
        raise RuntimeError(
            f"Ошибка перечисления USB через libusb1: {type(exc).__name__}: {exc}"
        ) from exc

    results: list[UsbDeviceInfo] = []
    for dev in devices:
        try:
            vid = int(dev.idVendor)
            pid = int(dev.idProduct)
        except Exception as exc:
            if on_diagnostic:
                on_diagnostic(f"USB: пропущен дескриптор, который не удалось прочитать: {exc}")
            continue
        if vid != VENDOR_ID or pid not in PRODUCT_IDS:
            continue
        bus = getattr(dev, "bus", None)
        address = getattr(dev, "address", None)
        label = (
            f"DJI Mic Mini 2S candidate ({pid:04X}) · "
            f"{bus if bus is not None else '?'}:{address if address is not None else '?'}"
        )
        results.append(UsbDeviceInfo(dev, vid, pid, bus, address, label))

    results.sort(key=lambda item: (item.bus or 0, item.address or 0))
    if on_diagnostic:
        on_diagnostic(
            f"USB scan complete: enumerated {len(devices)} USB device(s); "
            f"Mini 2S VID/PID matches: {len(results)} "
            f"(VID 0x{VENDOR_ID:04X}, PID "
            + "/".join(f"0x{x:04X}" for x in PRODUCT_IDS)
            + ")."
        )
        for item in results:
            on_diagnostic(f"USB candidate: {item.label}")
    return results


class ClaimedMini2S:
    """Owns the Mini 2S vendor interface for one USB session."""

    def __init__(self, device: Any, on_diagnostic: Diagnostic | None = None):
        self.device = device
        self.on_diagnostic = on_diagnostic
        self.claimed = False
        self.detached = False
        self._usb = None
        self._util = None
        self.endpoint_descriptor_locations: list[tuple[int, int]] = []
        self.interface_number: int | None = None
        self.alternate_setting: int | None = None

    def _log(self, message: str) -> None:
        if self.on_diagnostic:
            self.on_diagnostic(message)

    def open(self) -> None:
        try:
            import usb.core
            import usb.util
        except ImportError as exc:
            raise RuntimeError(
            "PyUSB is not installed. Run setup-linux.sh or setup.ps1 first."
        ) from exc
        self._usb, self._util = usb.core, usb.util
        dev = self.device

        # Match the upstream CLI's tolerant configuration handling: on some
        # Windows composite devices GET_CONFIGURATION may fail even though the
        # device is usable. SET_CONFIGURATION is therefore best-effort, not a
        # reason to silently reject an otherwise matching receiver.
        cfg = None
        try:
            cfg = dev.get_active_configuration()
        except usb.core.USBError:
            cfg = None
        if cfg is None:
            try:
                dev.set_configuration()
            except usb.core.USBError:
                pass
            try:
                cfg = dev.get_active_configuration()
            except usb.core.USBError:
                cfg = None
        if cfg is None:
            # Descriptor access is read-only and can still expose interfaces
            # when the active-configuration request was unavailable.
            try:
                cfg = dev[0]
            except Exception as exc:
                raise RuntimeError(
                    "Не удалось прочитать USB configuration descriptor; "
                    f"последняя ошибка: {type(exc).__name__}: {exc}"
                ) from exc

        # Windows needs the tested host-side WinUSB mapping. Linux must claim
        # the interface descriptor that exposes the bulk pair itself (usually
        # interface 3 / alt 1 on this composite receiver).
        self.endpoint_descriptor_locations = find_bulk_endpoint_locations(cfg)
        if not self.endpoint_descriptor_locations:
            raise RuntimeError(
                "USB configuration does not expose the expected Mini 2S bulk "
                "endpoint pair 0x84/0x04 on any interface alternate setting. "
                "No interface was claimed."
            )
        self.interface_number, self.alternate_setting = select_host_interface(
            self.endpoint_descriptor_locations
        )
        interface_number = self.interface_number
        alternate_setting = self.alternate_setting
        location_text = ", ".join(
            f"{number}/{alternate}"
            for number, alternate in self.endpoint_descriptor_locations
        )
        host_mapping = (
            f"Windows MI_04 mapping -> interface {interface_number}/alt {alternate_setting}"
            if os.name == "nt"
            else f"Linux descriptor interface -> interface {interface_number}/alt {alternate_setting}"
        )
        self._log(
            f"USB descriptors: bulk endpoints 0x84/0x04 found at {location_text}; "
            f"selected {host_mapping}."
        )

        # Detach only the selected vendor interface; do not touch the normal
        # audio/HID interfaces exposed by the receiver.
        try:
            if dev.is_kernel_driver_active(interface_number):
                dev.detach_kernel_driver(interface_number)
                self.detached = True
        except (NotImplementedError, AttributeError, usb.core.USBError):
            # Windows WinUSB and some libusb configurations do not implement
            # kernel-driver inspection; the explicit claim below remains authoritative.
            pass

        try:
            self._log(f"USB: claim_interface({interface_number})...")
            usb.util.claim_interface(dev, interface_number)
            self.claimed = True
            self._log(
                f"USB: claim_interface({interface_number}) succeeded; "
                f"set_interface_altsetting({interface_number}, {alternate_setting})..."
            )
            dev.set_interface_altsetting(
                interface=interface_number,
                alternate_setting=alternate_setting,
            )
            self._log(
                f"USB: interface {interface_number} / alt {alternate_setting} acquired; "
                f"Bulk IN 0x{ENDPOINT_IN:02X}, OUT 0x{ENDPOINT_OUT:02X}."
            )
        except Exception as exc:
            if os.name == "nt":
                hint = "Check that WinUSB is assigned to MI_04 / Interface 4."
            else:
                hint = (
                    "Check the DJI Mic Hub udev rule and user access to /dev/bus/usb. "
                    "Do not run the whole application as root."
                )
            raise RuntimeError(
                f"Could not claim DJI vendor interface {interface_number} / alt {alternate_setting}. "
                f"{hint} Another process may also be holding the interface. "
                f"Cause: {type(exc).__name__}: {exc}"
            ) from exc

    def read(self, size: int = 1024, timeout: int = 100) -> bytes:
        return bytes(self.device.read(ENDPOINT_IN, size, timeout=timeout))

    def write(self, packet: bytes, timeout: int = 1000) -> int:
        return int(self.device.write(ENDPOINT_OUT, packet, timeout=timeout))

    def clear_halt(self, endpoint: int) -> None:
        """Clear a halted bulk endpoint through PyUSB's Device API."""
        if self._usb is None:
            raise RuntimeError("USB session is not open")
        try:
            self.device.clear_halt(int(endpoint))
        except Exception as exc:
            raise RuntimeError(
                f"PyUSB Device.clear_halt(0x{int(endpoint):02X}) failed: "
                f"{type(exc).__name__}: {exc}"
            ) from exc

    def close(self) -> None:
        if self._util is None:
            return
        if self.claimed:
            try:
                if self.interface_number is not None:
                    self._util.release_interface(self.device, self.interface_number)
            except Exception:
                pass
            self.claimed = False
        if self.detached:
            try:
                if self.interface_number is not None:
                    self.device.attach_kernel_driver(self.interface_number)
            except Exception:
                pass
            self.detached = False
        try:
            self._util.dispose_resources(self.device)
        except Exception:
            pass
