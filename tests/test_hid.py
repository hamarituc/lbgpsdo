"""Exercise both Python HID APIs without opening a USB device."""

import runpy
import struct
import sys
import unittest
from pathlib import Path
from types import ModuleType
from unittest.mock import Mock, patch


SCRIPT = Path(__file__).resolve().parents[1] / "lbgpsdo.py"
LBE142X = SCRIPT.with_name("lbe142x.py")
PATH = b"/dev/hidraw1"


def backend(name, constructor):
    module = ModuleType(name)
    module.enumerate = Mock(return_value=[dict(
        vendor_id=0x1dd2, product_id=0x2210, path=PATH, serial_number="test",
        manufacturer_string="Leo Bodnar", product_string="GPSDO", release_number=0x0117,
    )])
    setattr(module, constructor, Mock())
    return module


def load(hid, hidraw=None, platform="linux", script=SCRIPT):
    with patch.dict(sys.modules, hid=hid, hidraw=hidraw), patch.object(sys, "platform", platform), \
            patch.object(sys, "path", [str(script.parent)] + sys.path):
        return runpy.run_path(str(script))


class HidTest(unittest.TestCase):
    def test_lbe1421_status_with_either_binding(self):
        for api, platform, have_raw in [
            ("Device", "linux", True), ("device", "linux", True),
            ("device", "linux", False), ("device", "darwin", True),
            ("device", "win32", True),
        ]:
            with self.subTest(api=api, platform=platform, have_raw=have_raw):
                hid = backend("hid", api)
                raw = backend("hidraw", "device")
                use_raw = api == "device" and platform == "linux" and have_raw
                selected, unused = (raw, hid) if use_raw else (hid, raw)
                selected.enumerate.return_value[0]["product_id"] = 0x2444
                dev = getattr(selected, api).return_value
                report = bytearray(60)
                report[1] = 0x27
                struct.pack_into("<I", report, 6, 10000000)
                struct.pack_into("<I", report, 14, 25000000)
                report[21:23] = bytes([5, 4])
                dev.get_feature_report.return_value = bytes(report) if api == "Device" else list(report)
                app = load(hid, raw if have_raw else None, platform, LBE142X)
                self.assertIs(app["hid"], hid)
                clock = app["GPSDODevice"].open(device=PATH.decode())
                selected.enumerate.assert_called_once_with()
                unused.enumerate.assert_not_called()
                if api == "Device":
                    hid.Device.assert_called_once_with(path=PATH)
                else:
                    dev.open_path.assert_called_once_with(PATH)
                dev.get_feature_report.assert_called_once_with(0x4b, 60)
                dev.send_feature_report.assert_not_called()
                self.assertEqual((clock.f1, clock.f2, clock.gnss, clock.dynamic), (10000000, 25000000, 5, 4))
                self.assertTrue(clock.pll_lock and clock.sat_lock and clock.out1)
                self.assertFalse(clock.out2)
                del clock
                dev.close.assert_called_once_with()

    def test_unusable_hidraw_falls_back_to_hid(self):
        hid = backend("hid", "device")
        raw = backend("hidraw", "device")
        raw.device = None
        app = load(hid, raw)
        clock = app["GPSDODevice"].open()
        hid.device.return_value.open_path.assert_called_once_with(PATH)
        raw.enumerate.assert_not_called()
        del clock

    def test_lbe1421_failed_status_read_never_writes(self):
        hid = backend("hid", "device")
        hid.enumerate.return_value[0]["product_id"] = 0x2444
        dev = hid.device.return_value
        dev.get_feature_report.return_value = -1
        dev.error.return_value = "disconnected"
        app = load(hid, script=LBE142X)
        with self.assertRaisesRegex(OSError, "disconnected"):
            app["GPSDODevice"].open()
        dev.send_feature_report.assert_not_called()

    def test_unknown_binding_reports_an_installation_error(self):
        for script in (SCRIPT, LBE142X):
            with self.subTest(script=script), self.assertRaisesRegex(ImportError, "hidapi"):
                load(ModuleType("hid"), script=script)

    def test_native_device_keeps_priority(self):
        hid = backend("hid", "Device")
        raw = backend("hidraw", "device")
        app = load(hid, raw)
        clock = app["GPSDODevice"].open(device=PATH.decode())
        self.assertIs(app["hid"], hid)
        self.assertIs(clock.device, hid.Device.return_value)
        hid.Device.assert_called_once_with(path=PATH)
        raw.enumerate.assert_not_called()

    def test_hidapi_uses_same_backend_for_discovery_and_open(self):
        for platform, have_raw in [("linux", True), ("linux", False), ("win32", True)]:
            with self.subTest(platform=platform, have_raw=have_raw):
                hid = backend("hid", "device")
                raw = backend("hidraw", "device")
                app = load(hid, raw if have_raw else None, platform)
                self.assertIs(app["hid"], hid)
                selected, unused = (raw, hid) if platform == "linux" and have_raw else (hid, raw)
                clock = app["GPSDODevice"].open(device=PATH.decode())
                selected.enumerate.assert_called_once_with()
                unused.enumerate.assert_not_called()
                dev = selected.device.return_value
                dev.open_path.assert_called_once_with(PATH)
                dev.read.return_value = [7, 2]
                dev.get_feature_report.return_value = [0, 1, 2, 3, 4] + [0] * 55
                self.assertEqual(clock.read_status(), dict(loss_count=7, sat_lock=True, pll_lock=False))
                self.assertEqual(clock.read_config(update=False)["fin"], 0x040302)
                dev.get_feature_report.assert_called_once_with(9, 60)
                clock.identify(0)
                dev.send_feature_report.assert_called_once_with(bytes([0, 2]) + bytes(58))
                del clock
                dev.close.assert_called_once_with()

    def test_negative_transfer_results_raise(self):
        hid = backend("hid", "device")
        clock = load(hid)["GPSDODevice"].open()
        dev = hid.device.return_value
        dev.error.return_value = "disconnected"
        dev.read.return_value = -1
        dev.get_feature_report.return_value = -1
        dev.send_feature_report.return_value = -1
        for operation in [clock.read_status, clock.read_config, lambda: clock.identify(0)]:
            with self.assertRaisesRegex(OSError, "disconnected"):
                operation()
