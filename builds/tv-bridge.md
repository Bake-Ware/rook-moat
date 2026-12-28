# The remote bridge

A Bluetooth voice remote, and a small ESP32 board that it pairs with instead of its TV. Parts are in the
[README](../README.md#1-the-remote-bridge-a-cheap-voice-remote-plus-an-esp32).

## Wiring

| From | To | |
|---|---|---|
| OLED SDA | XIAO D4 (GPIO6) | |
| OLED SCL | XIAO D5 (GPIO7) | |
| OLED VCC | 3V3 | |
| OLED GND | GND | |
| XIAO D1 (GPIO3) | S8050 base, through a resistor | Optional, for infrared. The value was **not recorded**; 1k is used for the same job in the [TiVo remote](tivo-remote.md). |
| S8050 collector | IR LED cathode, with a series resistor | Value **not recorded** |
| S8050 emitter | GND | |
| Cell + and - | The two battery pads under the board | Optional. Check the polarity before you solder. |

The firmware lets you choose another pin for the IR LED (`remote.ir`, action `pin`).

## Build and flash

```
cd firmware/bridge
ROOK_HUB=http://hub.example.com pio run -t upload
```

`upload` writes a new board whole. For a bridge that already has settings, use `scripts/flash_app.py`: it writes the spare
slot only and leaves the rest alone.

The hub address must be `http://`: with Bluetooth and Wi-Fi up, the chip has no memory left for TLS. The link itself is
encrypted, but a join token would cross in the clear, so approve the bridge's key on the hub and give it no token.

## Set it up

Over USB, at 115200 baud: `wifi <network> <password>`, `hub <address>`, `name <name>`, then `status`. It knocks on the hub;
approve it there. It then looks for a remote to pair with: hold the remote's pairing keys as its leaflet says.

The Guide key opens the menu. Its tabs are Devices, Assistant, Games and Settings.

## What the hub sees

Each press is an event, `remote.button`, with the key's name, whether it was a short or a long press, and which device it was
meant for. Make a job on the hub that matches it and calls what you like. The full list of what the bridge can do is in
[docs/firmware.md](../docs/firmware.md#the-bridge-the-onn-remote).
