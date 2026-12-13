# Release process

The `Build and publish Windows release` workflow runs on a Windows GitHub-hosted runner. It installs Python 3.13, installs the pinned project build dependencies, checks dependency consistency, runs pytest and the offscreen Qt GUI preflight, builds the PyInstaller `onedir` package, collects applicable third-party license texts, and compiles the bilingual Inno Setup installer.

The public product release is fixed to version `1.0.0`. The workflow accepts only tag `v1.0.0`; its default is `v1.0.0`. It prepares these assets:

- `DJI-Mic-Hub-v1.0.0-Setup.exe` — guided Windows installer with language selection and the matching English or Russian license page;
- `DJI-Mic-Hub-v1.0.0-portable.zip` — complete portable folder including `DJI Mic Hub.exe`, Qt/libusb runtime files and license notices;
- `DJI-Mic-Hub-v1.0.0-source.zip` — source tree at the release commit, including build scripts and both language licenses;
- `SHA256SUMS.txt` — SHA-256 checksums for the release assets.

To publish, push the clean `main` branch to the new repository, then open **Actions → Build and publish Windows release → Run workflow** and run it with the fixed `v1.0.0` tag. The workflow creates the annotated tag if it does not exist and publishes the GitHub Release with the bilingual description in `docs/RELEASE_DESCRIPTION_1.0.0.md`.

For local installer builds, install Inno Setup 7 from the [official downloads page](https://jrsoftware.org/inno-setup/downloads). The build script locates `ISCC.exe` automatically or accepts its path through `INNO_SETUP_COMPILER`.

The Windows runner verifies packaging, not physical hardware. Hardware compatibility notes are maintained in the README and `docs/KNOWN_LIMITATIONS.md`.
