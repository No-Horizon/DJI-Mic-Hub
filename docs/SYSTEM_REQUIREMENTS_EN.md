# System requirements and compatibility

## Supported target

- DJI Mic Mini 2S receiver connected over USB.
- Windows 11 x64 is the only operating system tested with the physical receiver for this project release.
- Python 3.13 x64 is required only when running from source or building the application.

## Not verified

Windows 10 x64 may work but has not been tested. Windows ARM, Linux and macOS are not tested. Other DJI Mic products are outside the current compatibility target.

## USB access

On the tested Windows system, the receiver vendor interface `MI_04` is bound to WinUSB. See [USB_DRIVER_WINDOWS_EN.md](USB_DRIVER_WINDOWS_EN.md) before changing any driver binding.
