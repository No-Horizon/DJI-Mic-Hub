from __future__ import annotations

from types import ModuleType, SimpleNamespace
import sys

import pytest

import dji_mic_hub.transport.usb_backend as usb_backend

from dji_mic_hub.transport.usb_backend import (
    ENDPOINT_IN, ENDPOINT_OUT, PRODUCT_IDS, USB_ALT_SETTING, USB_INTERFACE,
    VENDOR_ID, ClaimedMini2S, find_bulk_endpoint_locations, select_host_interface,
    validate_bulk_endpoints,
)


def test_mini2s_usb_identity_and_interface_constants():
    assert VENDOR_ID == 0x2CA3
    assert PRODUCT_IDS == (0x4015, 0x4115)
    assert USB_INTERFACE == 4
    assert USB_ALT_SETTING == 1
    assert ENDPOINT_IN == 0x84
    assert ENDPOINT_OUT == 0x04


def test_endpoint_pair_requires_bulk_in_and_out():
    endpoints = [
        SimpleNamespace(bEndpointAddress=ENDPOINT_IN, bmAttributes=0x02),
        SimpleNamespace(bEndpointAddress=ENDPOINT_OUT, bmAttributes=0x02),
    ]
    assert validate_bulk_endpoints(endpoints) == {ENDPOINT_IN: 2, ENDPOINT_OUT: 2}


def test_endpoint_pair_rejects_interrupt_endpoint():
    endpoints = [
        SimpleNamespace(bEndpointAddress=ENDPOINT_IN, bmAttributes=0x03),
        SimpleNamespace(bEndpointAddress=ENDPOINT_OUT, bmAttributes=0x02),
    ]
    with pytest.raises(RuntimeError, match="not USB Bulk"):
        validate_bulk_endpoints(endpoints)


def test_endpoint_pair_rejects_missing_endpoint():
    endpoint = SimpleNamespace(bEndpointAddress=ENDPOINT_IN, bmAttributes=0x02)
    with pytest.raises(RuntimeError, match="not found"):
        validate_bulk_endpoints([endpoint])


class FakeInterface:
    def __init__(self, number, alternate, endpoints=()):
        self.bInterfaceNumber = number
        self.bAlternateSetting = alternate
        self._endpoints = list(endpoints)

    def __iter__(self):
        return iter(self._endpoints)


class FakeConfiguration:
    def __init__(self, interfaces):
        self._interfaces = list(interfaces)
        self._lookup = {
            (item.bInterfaceNumber, item.bAlternateSetting): item
            for item in self._interfaces
        }

    def __iter__(self):
        return iter(self._interfaces)

    def __getitem__(self, key):
        if key not in self._lookup:
            raise IndexError("Invalid alternate setting index")
        return self._lookup[key]


def test_endpoint_pair_can_be_described_under_different_tuple_than_winusb_claim():
    # Reproduces the user's actual report: descriptor endpoints are exposed
    # at (3, 1), while Windows has WinUSB bound to MI_04 and the direct probe
    # successfully claims interface 4 / alt 1 and reads endpoint 0x84.
    config = FakeConfiguration([
        FakeInterface(3, 0),
        FakeInterface(3, 1, [
            SimpleNamespace(bEndpointAddress=ENDPOINT_IN, bmAttributes=0x02),
            SimpleNamespace(bEndpointAddress=ENDPOINT_OUT, bmAttributes=0x02),
        ]),
        FakeInterface(4, 0, [
            SimpleNamespace(bEndpointAddress=0x85, bmAttributes=0x02),
            SimpleNamespace(bEndpointAddress=0x05, bmAttributes=0x02),
        ]),
    ])
    assert find_bulk_endpoint_locations(config) == [(3, 1)]
    # The host-side acquisition constants stay on the tuple validated by the
    # read-only probe, rather than being silently changed to descriptor index 3.
    assert USB_INTERFACE == 4
    assert USB_ALT_SETTING == 1


def test_endpoint_scan_rejects_configuration_without_protocol_bulk_pair():
    config = FakeConfiguration([
        FakeInterface(3, 1, [
            SimpleNamespace(bEndpointAddress=0x85, bmAttributes=0x02),
            SimpleNamespace(bEndpointAddress=0x05, bmAttributes=0x02),
        ]),
    ])
    assert find_bulk_endpoint_locations(config) == []


def test_clear_halt_uses_pyusb_device_method_not_usb_util():
    class FakeDevice:
        def __init__(self):
            self.cleared = []

        def clear_halt(self, endpoint):
            self.cleared.append(endpoint)

    device = FakeDevice()
    session = ClaimedMini2S(device)
    session._usb = object()  # mark wrapper open; no real USB is accessed
    session._util = SimpleNamespace()  # intentionally has no clear_halt attribute

    session.clear_halt(0x84)
    session.clear_halt(0x04)

    assert device.cleared == [0x84, 0x04]


def test_windows_keeps_verified_winusb_host_mapping():
    assert select_host_interface([(3, 1)], platform_name="nt") == (4, 1)


def test_linux_claims_descriptor_interface_that_owns_bulk_endpoints():
    assert select_host_interface([(3, 1)], platform_name="posix") == (3, 1)


def test_linux_prefers_alt_setting_one_if_multiple_bulk_locations_exist():
    assert select_host_interface([(5, 0), (4, 1), (3, 0)], platform_name="posix") == (4, 1)


def test_linux_interface_selection_rejects_empty_location_list():
    with pytest.raises(ValueError, match="No Mini 2S bulk endpoint interface"):
        select_host_interface([], platform_name="posix")


def test_claimed_session_uses_platform_selected_interface_and_restores_it(monkeypatch):
    fake_usb = ModuleType("usb")
    fake_usb.__path__ = []
    fake_core = ModuleType("usb.core")
    fake_util = ModuleType("usb.util")

    class FakeUSBError(Exception):
        pass

    fake_core.USBError = FakeUSBError
    fake_usb.core = fake_core
    fake_usb.util = fake_util

    claims = []
    releases = []
    fake_util.claim_interface = lambda device, number: claims.append(number)
    fake_util.release_interface = lambda device, number: releases.append(number)
    fake_util.dispose_resources = lambda device: None

    class FakeDevice:
        def __init__(self):
            self.detached = []
            self.attached = []
            self.alternates = []

        def get_active_configuration(self):
            return FakeConfiguration([
                FakeInterface(3, 0),
                FakeInterface(3, 1, [
                    SimpleNamespace(bEndpointAddress=ENDPOINT_IN, bmAttributes=0x02),
                    SimpleNamespace(bEndpointAddress=ENDPOINT_OUT, bmAttributes=0x02),
                ]),
                FakeInterface(4, 0),
            ])

        def is_kernel_driver_active(self, number):
            return True

        def detach_kernel_driver(self, number):
            self.detached.append(number)

        def set_interface_altsetting(self, *, interface, alternate_setting):
            self.alternates.append((interface, alternate_setting))

        def attach_kernel_driver(self, number):
            self.attached.append(number)

    monkeypatch.setitem(sys.modules, "usb", fake_usb)
    monkeypatch.setitem(sys.modules, "usb.core", fake_core)
    monkeypatch.setitem(sys.modules, "usb.util", fake_util)
    device = FakeDevice()
    session = ClaimedMini2S(device)

    expected_interface, expected_alt = select_host_interface([(3, 1)])
    session.open()

    assert session.interface_number == expected_interface
    assert session.alternate_setting == expected_alt
    assert claims == [expected_interface]
    assert device.detached == [expected_interface]
    assert device.alternates == [(expected_interface, expected_alt)]

    session.close()
    assert releases == [expected_interface]
    assert device.attached == [expected_interface]
