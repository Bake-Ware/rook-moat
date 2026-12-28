# Firmware for older Rooks

These ran on Rook 0.4 and 0.5. **None of them joins a Rook Core hub.** They still build, and are kept to be ported from.

| Folder | Device | Build |
|---|---|---|
| `remote-0.5` | The remote on 0.5, in four builds: `remote` (XIAO ESP32-S3), `bridge` (XIAO ESP32-C3), `gamepad` (T-Dongle-S3 with a DualShock 4) and `atom` (M5Stack ATOM Echo, see its `ATOM.md`). The first two have newer versions in [firmware](../firmware). | `pio run -e gamepad` |
| `dongle-s3` | LilyGO T-Dongle-S3 as a USB keyboard, mouse and drive, 0.7.0. `rook/plugins/dongle-s3/plugin.yaml` is read when it builds. | In `firmware`: copy `include/secrets.h.example` to `include/secrets.h`, then `pio run` |
| `dongle-rp2040` | Waveshare RP2040-Zero as a USB keyboard and mouse, worked by the computer's own Rook worker | `pio run` |

To bring one to Rook Core, put its board on `firmware/rookcore` the way `firmware/bridge/src/corelink.cpp` did for the bridge.
