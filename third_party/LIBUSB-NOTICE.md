# libusb / libusb-package notice

`libusb-package` distributes Python wrapper code under Apache License 2.0 and locates/packages the libusb shared library. The libusb library is licensed under LGPL 2.1 (see the upstream license and package metadata for the exact version used by a build).

- Python package: <https://pypi.org/project/libusb-package/>
- libusb source: <https://github.com/libusb/libusb>
- Apache License 2.0: <https://www.apache.org/licenses/LICENSE-2.0>
- GNU LGPL 2.1: <https://www.gnu.org/licenses/old-licenses/lgpl-2.1.html>

The recommended Windows release uses PyInstaller `onedir`, leaving shared libraries as separate files so users can replace compatible LGPL-covered libraries. The release builder collects package-provided license/notice files and Qt license files into `ThirdPartyLicenses/`. Do not remove those files or replace the `onedir` release with a statically merged or otherwise non-replaceable library build without re-evaluating the applicable license obligations.
