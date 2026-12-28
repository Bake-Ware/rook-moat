# Rook Moat

Small, cheap hardware that puts [Rook](https://github.com/Bake-Ware/rook) in your hand, on your desk and around the
house: firmware, wiring, printable cases and parts lists.

**Moat and mote.** Rook is the castle. The **moat** is this whole project: the ring of small devices around it. A
**mote** is one of those devices. So you build a mote, and your motes make up your moat.

**The builds here are examples.** They are the ones that happened to get made. The idea works with any
Bluetooth-capable microcontroller, as long as it also has Wi-Fi or some other way to reach your hub. The firmware here
is written for the ESP32 family (ESP32-S3 and ESP32-C3), so another chip needs a port first. [What a port
takes](#using-another-chip) is short.

- [What it is for](#what-it-is-for)
- [The builds](#the-builds), each with its parts
- [Lucky, an AI friend for children](#lucky)
- [Getting started](#getting-started)
- [Using another chip](#using-another-chip)
- [What is in this repository](#what-is-in-this-repository)

## What it is for

**Start with a cheap voice remote.** The Bluetooth remote from a budget streaming box has a dozen or more buttons, a
microphone and its own batteries. Pair it with a small ESP32 board and it stops being a TV remote: every key,
and the microphone, now belongs to Rook. From the couch you can reach whatever your hub can reach, by button or by voice:
your computers, your TVs, your agents, your files.

What that gets you, and how far along each part is:

| Use | State |
|---|---|
| **Any key does anything.** A press goes to the hub as an event, and a job on the hub can turn it into any call on any machine. | Works |
| **An agent asks you something** on the little screen, and waits until you press an answer. | Works |
| **One remote, many devices.** Profiles choose what the keys are for: this TV, that TV, the games machine. | Works |
| **A screen on your desk** that shows text from an agent, the hub's state and the battery. | Works |
| **Updates from the hub.** Give the hub a build once, and every mote of that kind takes it, and goes back by itself if the new one cannot reach the hub. | Works |
| **Tetris**, on the remote bridge and on the round mote. | Works |
| **Plain infrared.** The bridge keeps IR codes and sends them itself, so a TV with no network still obeys. | Built. It sends the codes; nobody has yet watched a TV obey it since the move to Rook Core. |
| **Hold the button and talk** to your house agent, and read the answer on the screen. | Worked on the earlier 0.5 firmware. The bridge still records and sends the voice; the whole way is not proven on Rook Core yet. It needs a house agent such as [Rookie](https://github.com/Bake-Ware/rookie). |
| **A game controller as a mote.** A DualShock 4 plugged into an ESP32-S3 plays the part of the remote. | Worked on 0.5, not ported yet |
| **Push to talk on a cube.** One button, a microphone and a speaker. | Worked on 0.5, not ported yet |

Ideas, not built: a universal remote with its own learning mode, a presence sensor in every room, a find-my-keys tag, a
macro pad, a wearable, a Sub-GHz radio for gates and sensors, a mote inside an old games controller.

## The builds

Parts come from the firmware, the case designs and the build notes. Where a value was never written down, the list says
**not recorded** instead of guessing. Pictures are renders, drawings and screen captures. Component pictures are credited in
[NOTICE](NOTICE); where a maker's picture may not be republished, there is a link to the product.

### 1. The remote bridge: a cheap voice remote plus an ESP32

<img src="images/bridge-screens.png" width="620" alt="Four screens of the remote bridge: the list of devices, a device chosen, a key sent by infrared, and a device's options">

The one to build first. The ESP32 board is the remote's Bluetooth host, so the remote itself needs no opening. The
screen shows which device the keys are for. Wiring and set-up: [builds/tv-bridge.md](builds/tv-bridge.md).

| Part | Which one | Notes |
|---|---|---|
| Voice remote | The Bluetooth voice remote of an onn Google TV box | Comes with the box. Walmart also sells [one on its own](https://www.walmart.com/ip/13709308534); that listing has not been tried here. No picture: it is the shop's. |
| Board | [Seeed Studio XIAO ESP32-C3](https://www.seeedstudio.com/Seeed-XIAO-ESP32C3-p-5431.html) | 4 MB flash. A C6 will not run this build. |
| Screen | SSD1306 OLED, 128 x 64, I2C, address 0x3C | |
| Infrared | One 940 nm IR LED and an S8050 NPN transistor | Optional. Resistor values **not recorded** for this build. |
| Power | USB, or one 18650 cell on the board's battery pads | |
| Case | None designed | |

<img src="images/xiao_esp32c3_pinout.jpg" width="440" alt="Seeed Studio XIAO ESP32-C3 and its pins">

State: runs on Rook Core (firmware `firmware/bridge`, 1.0.1). It reaches the hub over plain `http`, because the chip has no
memory left for TLS; the link inside is still encrypted.

### 2. The button remote

<img src="images/xiao_esp32s3.jpg" width="260" alt="Seeed Studio XIAO ESP32-S3">

Eleven buttons of its own and a narrow screen held upright. No picture of the finished thing exists that can go here.

| Part | Which one | Notes |
|---|---|---|
| Board | [Seeed Studio XIAO ESP32-S3](https://www.seeedstudio.com/XIAO-ESP32S3-p-5627.html) | 8 MB flash |
| Screen | SSD1306 OLED, 128 x 32, I2C, address 0x3C | SDA GPIO5, SCL GPIO6 |
| Buttons | 11 momentary switches, each to ground | Back, up, home, left, right, down, input, volume up, OK, mute, volume down |
| Button expander | PCF8574, address 0x20 | On the same two wires as the screen. The free pins 1 2 3 4 7 8 9 43 44 take buttons too. |
| Battery, case | | **Not recorded** |

State: the hardware ran on 0.5. The Rook Core firmware (`firmware/remote`, 1.0.0) builds and passes its tests on a PC
against a real hub, but has not been flashed to a remote yet.

### 3. The mote, 1.47 inch

<img src="images/mote-devices.png" width="180" alt="The 1.47 inch mote's screen: a list of its parts">

A board with a colour screen that is a Rook worker the moment it joins your Wi-Fi. No soldering.

| Part | Which one | Notes |
|---|---|---|
| Board | [Waveshare ESP32-S3-LCD-1.47B](https://www.waveshare.com/esp32-s3-lcd-1.47b.htm) | ESP32-S3R8, 16 MB flash, 8 MB PSRAM, 172 x 320 ST7789 screen, motion sensor, microSD slot, one RGB LED |
| Cable | USB-C | Power, and the first flash |
| Battery | One lithium cell | Optional. The firmware reads its charge. |

State: runs on Rook Core (`firmware/mote`, 0.2.1). The motion sensor and the LED are not used yet.

### 4. The round mote, 1.32 inch

<img src="images/round-mote-text.png" width="200" alt="Round mote showing text from Rook"> <img src="images/round-mote-devices.png" width="200" alt="Round mote's device list"> <img src="images/round-mote-tetris.png" width="200" alt="Tetris on the round mote">

The same firmware on a round touch screen.

| Part | Which one | Notes |
|---|---|---|
| Board | [Waveshare ESP32-S3-Touch-AMOLED-1.32](https://www.waveshare.com/esp32-s3-touch-amoled-1.32.htm) | 8 MB flash, 8 MB PSRAM, 466 x 466 AMOLED, touch, audio chip with a microphone |
| Cable | USB-C | |
| Battery | One lithium cell | Optional. The board switches off on battery with its PWR key. |

State: runs on Rook Core (`firmware/mote`). There is no voice path yet, so its microphone and speaker output are idle.

### 5. The TiVo remote housing

<img src="images/tivo-remote-front.png" width="430" alt="Render of a long remote with the stock TiVo keys and a small screen at the bottom"> <img src="images/tivo-remote-exploded.png" width="260" alt="The same remote taken apart">

A new body for the buttons of a TiVo Stream 4K remote, with room for a mote, a big battery, two microphones and a speaker. The
renders show an early revision; the files are the latest (2.9). Case files are in [cases/tivo-remote](cases/tivo-remote);
printing, screws and wiring in [builds/tivo-remote.md](builds/tivo-remote.md).

| Part | Which one | Notes |
|---|---|---|
| Donor | TiVo Stream 4K voice remote | Its circuit board and rubber keys |
| Board | Waveshare ESP32-S3-LCD-1.47B | As in build 3 |
| Battery | 103395 lithium cell | 10 x 33 x 95 mm |
| Sound out | GY-PCM5102 audio board, PAM8403 amplifier board, a small speaker | The speaker came out of a Wiimote |
| Sound in | 2 INMP441 microphone boards | |
| Infrared | The donor's own IR LED | |
| Bluetooth link to the donor's keys | Seeed Studio XIAO nRF52840 | Optional |
| Small parts | 2 S8050 transistors, 1 AO3401 transistor, resistors (1 of 15 ohm, 2 of 1k, 3 of 10k, 1 of 100k), 1 capacitor of 470 uF | For the IR LED and the amplifier's power switch |
| Screws | 4 M2x7 with nuts and insulating washers, 3 M2x10 self-tapping, 2 M2x16 self-tapping | |
| Charging | A magnetic USB-C tip | Optional |
| Filament | 53 g of PLA | About 1 h 50 min on a Bambu X1C |

State: the case is printed and assembled in PLA. The wiring is a plan on paper: **no firmware here drives the sound,
infrared or keys of this build yet.**

### 6. The wand

<img src="images/wand-front.png" width="430" alt="Render of a pistol-grip remote with a light ring at the nose"> <img src="images/wand-exploded.png" width="330" alt="The wand taken apart">

A pistol-grip remote that points, with a trigger. **Shelved, and never printed.** The model and its notes are in
[cases/wand](cases/wand), for anybody who wants to take it further.

| Part | Which one | Notes |
|---|---|---|
| Donor | A Wii Remote | Keys, trigger, rumble motor, speaker and the infrared camera. None was measured, so check before you print. |
| Board | Waveshare ESP32-S3-LCD-1.47B | |
| Button board | A 70 x 30 mm protoboard and a PCF8575 expander | |
| Battery | 103395 lithium cell | |
| Sound | GY-PCM5102, PAM8403, INMP441 | |
| Light | WS2812 LEDs in a clear ring, one IR LED | |
| Module bay | Pogo pins | |
| Fasteners | 17 M2 screws, 16 magnets of 6 x 2 mm | |
| Filament | About 113 g of PLA | Estimate |

### 7. Older devices

These ran on Rook 0.4 and 0.5. Their code is in [legacy](legacy) and still builds, but it **does not join a Rook Core hub**
until somebody ports it.

<img src="images/tdongle_s3.webp" width="190" alt="LilyGO T-Dongle-S3"> <img src="images/rp2040_zero.png" width="190" alt="Waveshare RP2040-Zero">

| Device | Parts | What it did |
|---|---|---|
| Gamepad mote | [LilyGO T-Dongle-S3](https://lilygo.cc/en-us/products/t-dongle-s3), a DualShock 4, a USB OTG adapter, USB power | The controller's keys, light bar and motors as a Rook remote, with games on the small screen. A proof of concept, with no battery. |
| Voice cube | [M5Stack ATOM Echo](https://shop.m5stack.com/products/atom-echo-smart-speaker-dev-kit) | Press, talk, hear the answer |
| USB dongle | LilyGO T-Dongle-S3 | Keyboard, mouse, media keys and storage for the computer it is plugged into |
| Simple USB dongle | Waveshare RP2040-Zero, optional SSD1306 OLED | Keyboard and mouse only, through that computer's own Rook worker |

## Lucky

<img src="images/lucky-front.png" width="250" alt="Render of Lucky, a white desk cat with a round screen for a face"> <img src="images/lucky-faces.png" width="290" alt="Sixteen of Lucky's faces"> <img src="images/lucky-exploded.png" width="330" alt="Lucky taken apart">

Lucky is an AI assistant for children: a lucky cat for the desk with a round screen for a face. Say "Hey Lucky" and he plays
games, sings, tells jokes, sets timers, says what the weather will be, and remembers what he is told. A tap or a long press on
his face stops him listening. The wake word runs on his own chip. What is said after it goes to a small program on a computer at home,
which does the listening, the thinking and his voice.

**He gets to Rook only through a gate.** Rook can speak through him, find him, play a song, set his volume and ask how he is,
with the [`lucky` plugin](https://github.com/Bake-Ware/rook-plugins/tree/main/plugins/lucky). The other way round, almost
nothing is open:

- The language model behind him has no tools at all. It cannot run anything.
- If a parent allows it, he can work **one** chosen TV, with a fixed list of words: on and off, louder and quieter, pause and
  play, home and back, open an app the TV has, look for a title. Left empty, the setting is off.
- That path and the alert below each have a key of their own, and neither opens anything else.

**He tells the parents when something is wrong.** If a child tells him that they want to die, that somebody is hurting them
or that they are in danger, he answers kindly, and the parents are told at once, at any hour: one gets an e-mail with the talk,
and the other's phone rings with it. Fixed rules check before he answers, and a model checks again after. This went live on
26 December 2026 in the home he was built for, and its test message got through.

**What it is not.** In a blind test on typed text it caught 129 of 130 worrying messages, and raised a false alarm on about 8 in 100
harmless ones. It has not been measured on real children's voices. It hears only what is said to him, and he can be off or
offline. It is one more pair of ears, never a replacement for an adult who is paying attention.

**Parts, version 2 (current)**

| Part | Which one | Notes |
|---|---|---|
| Board | [Waveshare ESP32-S3-Touch-LCD-1.46](https://docs.waveshare.com/ESP32-S3-Touch-LCD-1.46), with the cover glass | Round 412 x 412 touch screen, microphone, audio chip, 16 MB flash, 8 MB PSRAM |
| Speaker | 30 x 20 x 7 mm | Soldered to the board's speaker pads |
| Battery | 103665 lithium cell, 3000 mAh, with an MX1.25 plug | 10 x 36 x 65 mm |
| Screws | 9 M2x10, 6 M2 nuts | |
| Case | Two printed halves, 43 g and 69 g of PLA, and a 6 g test ring | 94 x 70 x 121 mm |
| Computer at home | One that can run speech recognition, a language model and a voice | |

**Parts, version 1**

| Part | Which one | Notes |
|---|---|---|
| Board | Waveshare ESP32-S3-Touch-AMOLED-1.32 | Its glass cracked when it was seated in the case, which is why version 2 has a board with cover glass |
| Speaker, battery, screws | As version 2 | |
| Case | Two printed halves, 103 g of PLA | About 4 h 40 min to print |

Lucky's own firmware, home program and case files are **not in this repository**.

## Getting started

You need a [Rook hub](https://github.com/Bake-Ware/rook), [PlatformIO](https://platformio.org) and a USB cable. For the
1.47 inch mote:

```
cd firmware/mote
pio run -e waveshare-s3-lcd-147b -t upload --upload-port /dev/ttyACM0
python scripts/mote_setup.py --wifi <network> --wifi-password-file <file> --hub https://hub.example.com
```

The mote knocks on the hub, and you approve it there as you would any new machine. From then on it is a worker: ask the hub
what it can do, or have an agent call `screen.text`.

Every board, setting and serial command is in [firmware/README.md](firmware/README.md) and
[docs/firmware.md](docs/firmware.md).

**Updates.** Build a new version, hand the file to the hub with `firmware.add`, and say with `firmware.want` which version that
kind of device runs. The hub keeps its own copies, so nothing on a device or a hub points at this repository.

## Using another chip

All of Rook's side is in `firmware/rookcore`: plain C++17 with no Arduino in it. The same code already runs on two ESP32 chips and,
for the tests, on a PC. For a new chip you write four small classes:

| Class | What it does |
|---|---|
| `Conn` and `Dialer` | Open a connection to the hub and move bytes; the time and random numbers |
| `Store` | Keep a few settings when the power is off |
| `Device` | Ties them together: the key's seed, threads, a log line, and facts about the board |

`firmware/host` is the shortest example. `firmware/remoteapp` adds the buttons, menu and screen on top, in the same way,
and the spare firmware slot that updates go into.

The chip needs a TCP connection to the hub, which usually means Wi-Fi. One with Bluetooth only can still be a mote if a nearby
machine speaks for it. Allow about 45 KB of free memory for the link, and more if you want TLS.

## What is in this repository

```
firmware/   the current firmware: the remote bridge, the button remote, the motes, and the shared code under them
builds/     wiring and assembly
cases/      printable cases, with their CAD files
images/     the pictures on this page
docs/       how the firmware works, in full
legacy/     firmware for Rook 0.4 and 0.5: the gamepad, the voice cube, the USB dongles
tests/      the firmware built for a PC and run against a real hub
```

The `.fission` files open in [Fission](https://github.com/Bake-Ware/fission); the STEP and STL files open anywhere.

The tests need g++, make and a Rook checkout with its `requirements.txt`:

```
ROOK_CHECKOUT=/path/to/rook pytest
```

This code grew up inside Rook until 28 December 2026 and came here with its history. A pull request numbered
`Bake-Ware/rook#...` in a commit is Rook's.

Apache License 2.0: [LICENSE](LICENSE), and [NOTICE](NOTICE) for the libraries and pictures that are other people's.
