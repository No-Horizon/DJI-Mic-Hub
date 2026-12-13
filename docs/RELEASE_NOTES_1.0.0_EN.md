# DJI Mic Hub 1.0.0

The consolidated Windows release for DJI Mic Mini 2S.

## Included functionality

- USB receiver discovery with device-identity checking; no Bluetooth device-control path.
- Receiver audio modes (Mono / Stereo / 4CH) and receiver options, including Safety Track, clipping control, Auto Off, camera-follow behavior and Plug-Free External Speaker.
- Four TX address slots with live connection state, battery, input level, recording state and individual transmitter cards.
- Per-transmitter gain and Voice Tone, plus shared TX-group controls exposed by the Mini 2S protocol.
- Correctly rendered TX card headers: each card includes the transmitter image, slot label and connection state.
- Internal recording controls, recording-format options, REC Stop Lock and receiver-reported recording/capacity status.
- WAV storage browser for Windows-mounted TX volumes: inspect, sort, play (when Qt Multimedia is available), copy, rename and permanently delete selected WAV files. Formatting remains a separate destructive action.
- English-default / Russian interface selection, dark/light themes, JSON configuration import/export, decoded state, USB diagnostics and reconnect recovery.

## Important storage note

The storage browser requires Windows to mount transmitter storage over USB. Wireless access to Mini 2S recordings through the receiver, Bluetooth or the TX–RX radio link is not implemented. Rename and delete operate on actual files; back up important recordings first. Formatting transmitter memory is a separate destructive operation.

## Compatibility

Windows 11 x64 is the only operating system with physical receiver testing for this release. Windows 10, Windows on ARM, Linux and macOS are not verified. TX3/TX4 protocol slots are implemented and tested in software; simultaneous operation with four physical transmitters is not fully hardware-verified. Other DJI Mic products are outside the supported target.

## Downloads

- `DJI-Mic-Hub-v1.0.0-Setup.exe` — bilingual Windows installer.
- `DJI-Mic-Hub-v1.0.0-portable.zip` — complete portable `onedir` package.
- `DJI-Mic-Hub-v1.0.0-source.zip` — source archive and build scripts.
- `SHA256SUMS.txt` — SHA-256 checksums.

## License

Original DJI Mic Hub components are distributed under the Limited Proprietary Source-Available License 1.0.0. Non-commercial use and free redistribution are allowed only under its conditions. Commercial/business use, paid distribution and monetization require the Rights Holder's prior written permission. Third-party components retain their own licenses and notices.
