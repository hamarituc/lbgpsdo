# SPDX-License-Identifier: GPL-3.0-or-later
"""Common device access for the two Python bindings named hid."""

import sys
from contextlib import suppress


def _has_api(module, constructor):
    return callable(getattr(module, "enumerate", None)) and callable(getattr(module, constructor, None))


def select_backend(hid):
    """Keep discovery and opening on the same backend, including Linux paths."""
    if _has_api(hid, "Device"):
        return hid
    if not _has_api(hid, "device"):
        raise ImportError("Unsupported hid module. Install either hidapi or hid in a clean environment.")

    # The project's udev rules apply to hidraw nodes. cython-hidapi may
    # also expose libusb paths, which cannot be passed to hidraw.open_path.
    if sys.platform.startswith("linux"):
        try:
            import hidraw
        except (ImportError, OSError):
            # An optional extension may lack its system library. Only
            # choose a fallback here, before obtaining any device paths.
            pass
        else:
            if _has_api(hidraw, "device"):
                return hidraw
    return hid


def open_device(backend, path):
    """Pass the original byte path back to the binding that enumerated it."""
    if callable(getattr(backend, "Device", None)):
        return backend.Device(path=path)
    return _CythonHidapiDevice(backend, path)


class _CythonHidapiDevice:
    """Expose the hid.Device methods used here on a cython-hidapi device."""

    def __init__(self, module, path):
        self.device = module.device()
        try:
            self._check(self.device.open_path(path))
        except Exception:
            # The caller never receives a handle to close on this path.
            with suppress(OSError):
                self.device.close()
            raise

    def _check(self, result):
        # Depending on its version the library returns -1 instead of raising.
        if isinstance(result, int) and result < 0:
            error = getattr(self.device, "error", None)
            message = error() if callable(error) else None
            raise OSError(message or "HID transfer failed")
        return result

    def _report(self, result):
        data = self._check(result)
        # bytes(n) would silently manufacture a report containing n zeroes.
        if isinstance(data, int) or data is None:
            raise OSError("Expected HID report data")
        return bytes(data)

    def read(self, size):
        return self._report(self.device.read(size))

    def get_feature_report(self, report_id, size):
        return self._report(self.device.get_feature_report(report_id, size))

    def send_feature_report(self, data):
        return self._check(self.device.send_feature_report(data))

    def close(self):
        self.device.close()
