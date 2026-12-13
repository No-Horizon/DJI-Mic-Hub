"""PyUSB backend discovery and Mini 2S interface acquisition.

Windows note: always use the libusb1 backend explicitly through
libusb-package. Falling back to PyUSB's implicit backend discovery can select
an unrelated libusb0 backend (or silently return no useful backend), which is
particularly confusing when WinUSB is installed only for one composite USB
interface.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any, Callable

VENDOR_ID = 0x2CA3
PRODUCT_IDS = (0x4015, 0x4115)
USB_INTERFACE = 4
USB_ALT_SETTING = 1
ENDPOINT_IN = 0x84
ENDPOINT_OUT = 0x04
_DLL_DIRECTORY_HANDLES: list[Any] = []
Diagnostic = Callable[[str], None]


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

    On the user's Windows Mini 2S composite device, PyUSB reports the 0x84/0x04
    endpoint pair under descriptor tuple (3, 1), while Windows binds WinUSB to
    PnP interface MI_04. A direct, read-only probe has independently confirmed
    that claim_interface(4) + SET_INTERFACE_ALTSETTING(4, 1) + bulk_read(0x84)
    succeeds. Therefore descriptor enumeration must not require the endpoint
    pair to be attached to cfg[(4, 1)]; descriptor tuple numbering and the
    host-side WinUSB interface selection are validated separately.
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
    """Load a real libusb1 backend or fail loudly; never fall back silently."""
    try:
        import libusb_package
        import usb.backend.libusb1
    except ImportError as exc:
        raise RuntimeError(
            "USB backend dependencies are missing. Re-run setup.ps1 to install "
            "PyUSB and libusb-package."
        ) from exc

    library_path = libusb_package.get_library_path()
    library_label = str(library_path) if library_path else "system libusb lookup"

    # PyInstaller/Windows may load libusb from a private package directory.
    # Add that directory to the DLL search path before libusb is initialized.
    if os.name == "nt" and library_path:
        try:
            dll_dir = str(Path(library_path).resolve().parent)
            if hasattr(os, "add_dll_directory"):
                _DLL_DIRECTORY_HANDLES.append(os.add_dll_directory(dll_dir))
        except (OSError, RuntimeError) as exc:
            raise RuntimeError(f"Не удалось добавить каталог libusb DLL: {exc}") from exc

    try:
        backend = usb.backend.libusb1.get_backend(
            find_library=libusb_package.find_library
        )
    except Exception as exc:
        raise RuntimeError(
            "Не удалось загрузить libusb1 backend. "
            f"DLL: {library_label}. Причина: {type(exc).__name__}: {exc}"
        ) from exc

    if backend is None:
        raise RuntimeError(
            "PyUSB не смог создать libusb1 backend. "
            f"Путь libusb: {library_label}. "
            "Проверь целостность пакета libusb-package в .venv и наличие "
            "libusb-1.0.dll в portable-сборке. Небезопасный backend по умолчанию "
            "не используется."
        )

    return backend, library_label


def find_supported_devices(on_diagnostic: Diagnostic | None = None) -> list[UsbDeviceInfo]:
    """Enumerate devices with an explicit libusb1 backend and report diagnostics."""
    try:
        import usb.core
    except ImportError as exc:
        raise RuntimeError("PyUSB is not installed. Run setup.ps1 first.") from exc

    backend, library_label = _get_backend()
    if on_diagnostic:
        on_diagnostic(
            "USB backend ready: PyUSB "
            f"{_distribution_version('pyusb')}, libusb-package "
            f"{_distribution_version('libusb-package')}; libusb: {library_label}; "
            f"backend: {type(backend).__name__}."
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
    """Owns the Windows-verified WinUSB interface 4 / alternate setting 1."""

    def __init__(self, device: Any, on_diagnostic: Diagnostic | None = None):
        self.device = device
        self.on_diagnostic = on_diagnostic
        self.claimed = False
        self.detached = False
        self._usb = None
        self._util = None
        self.endpoint_descriptor_locations: list[tuple[int, int]] = []

    def _log(self, message: str) -> None:
        if self.on_diagnostic:
            self.on_diagnostic(message)

    def open(self) -> None:
        try:
            import usb.core
            import usb.util
        except ImportError as exc:
            raise RuntimeError("PyUSB is not installed. Run setup.ps1 first.") from exc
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

        # Do not require cfg[(4, 1)] to contain endpoints 0x84/0x04. The
        # user's real Windows descriptor report shows those endpoints at
        # PyUSB descriptor tuple (3, 1), while PnP assigns WinUSB to MI_04.
        # Crucially, a live probe succeeded with claim(4), set_alt(4, 1),
        # and a read from 0x84. The old exact-tuple check rejected the device
        # before reaching that verified sequence.
        self.endpoint_descriptor_locations = find_bulk_endpoint_locations(cfg)
        if not self.endpoint_descriptor_locations:
            raise RuntimeError(
                "USB configuration does not expose the expected Mini 2S bulk "
                "endpoint pair 0x84/0x04 on any interface alternate setting. "
                "No interface was claimed."
            )
        location_text = ", ".join(
            f"descriptor {number}/alt {alternate}"
            for number, alternate in self.endpoint_descriptor_locations
        )
        self._log(
            f"USB descriptors: bulk endpoints 0x84/0x04 found at {location_text}. "
            f"Windows WinUSB acquisition will use interface {USB_INTERFACE} / "
            f"alt {USB_ALT_SETTING} (verified by read-only probe)."
        )

        # On Linux detach only vendor control interface. On Windows WinUSB is
        # normally the active driver; PyUSB may report this operation as
        # unsupported, so continue to the explicit claim attempt.
        try:
            if dev.is_kernel_driver_active(USB_INTERFACE):
                dev.detach_kernel_driver(USB_INTERFACE)
                self.detached = True
        except (NotImplementedError, AttributeError, usb.core.USBError):
            pass

        try:
            self._log(f"USB: claim_interface({USB_INTERFACE})...")
            usb.util.claim_interface(dev, USB_INTERFACE)
            self.claimed = True
            self._log(
                f"USB: claim_interface({USB_INTERFACE}) succeeded; "
                f"set_interface_altsetting({USB_INTERFACE}, {USB_ALT_SETTING})..."
            )
            dev.set_interface_altsetting(
                interface=USB_INTERFACE,
                alternate_setting=USB_ALT_SETTING,
            )
            self._log(
                f"USB: interface {USB_INTERFACE} / alt {USB_ALT_SETTING} acquired; "
                f"Bulk IN 0x{ENDPOINT_IN:02X}, OUT 0x{ENDPOINT_OUT:02X}."
            )
        except Exception as exc:
            raise RuntimeError(
                "Не удалось захватить DJI vendor interface 4 / alt 1. "
                "Проверь, что WinUSB установлен именно для Interface 4 и что "
                "другой процесс не удерживает интерфейс. "
                f"Ошибка: {type(exc).__name__}: {exc}"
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
                self._util.release_interface(self.device, USB_INTERFACE)
            except Exception:
                pass
            self.claimed = False
        if self.detached:
            try:
                self.device.attach_kernel_driver(USB_INTERFACE)
            except Exception:
                pass
            self.detached = False
        try:
            self._util.dispose_resources(self.device)
        except Exception:
            pass
