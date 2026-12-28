# The TiVo remote housing

A new body for a TiVo Stream 4K remote's circuit board and keys, with a 1.47 inch mote at the lower end. Parts are in the
[README](../README.md#5-the-tivo-remote-housing), files in [cases/tivo-remote](../cases/tivo-remote).

<img src="../images/tivo-remote-section.png" width="900" alt="The remote cut lengthwise: keys on top, battery under them, screen board at one end">

## Print

- `slab_C_plate.3mf` has both halves on one plate (256 x 256 mm bed), or print `slab_C_top.stl` and `slab_C_bottom.stl`.
- PLA came to about 53 g and 1 h 48 min on a Bambu X1C.
- Print `fit_test.stl` first. It is a short piece that shows whether the keys pass through your printer's holes.
- To change a size, open `slab_C.fission` and use Modify > Change Parameters, or edit the numbers at the top of `gen_slab.py`
  and run `python3 tools/export_C.py` with `FISSION` set to the Fission program.

## Assemble

1. Lift the remote's board and rubber keys out of the old shell, and set them in the top half.
2. Screen board in its window, with its USB-C at the end.
3. Boards and speaker in the bottom half, then the battery.
4. Close it with 4 M2x7 screws with nuts (put insulating washers where they touch the circuit board), 3 M2x10 and 2 M2x16
   self-tapping screws.

## Wiring plan

**A plan, not a finished build.** Today's mote firmware drives none of these pins. Pins are the ESP32-S3-LCD-1.47B's.

| What | Pins |
|---|---|
| Both INMP441 microphones | SCK GPIO4, WS GPIO5, SD GPIO6. L/R to GND on the left one, to 3V3 on the right one |
| PCM5102 audio board | BCK GPIO7, LCK GPIO8, DIN GPIO9, SCK to GND, VIN to 3V3. Solder jumpers: 1 low, 2 low, 3 high, 4 low |
| Audio board to amplifier | Left out through 10k to the amplifier's left in, and 1k from there to the amplifier's ground |
| Amplifier power switch | AO3401 in its supply: 100k from gate to source; an S8050 pulls the gate down, driven by GPIO10 through 10k. 470 uF across the amplifier's supply |
| Infrared | GPIO11 through 1k to an S8050's base, 10k from base to GND; collector through 15 ohm to the minus leg of the donor's IR LED, lifted off its board |
| Donor remote's power | Its battery pad to 3V3. **Never to the lithium cell** |
| XIAO nRF52840 (optional) | Its D7 to the ESP32's TXD, its D6 to RXD, its D1 to GPIO2 as a wake line |
| Leave alone | GPIO0 and VBUS. GPIO3 is spare |

Before the cell goes in: check with a meter that 3V3, the cell's plus and GND are not joined, and that the cell's plug matches
the board's polarity. Makers of loose cells do not agree on it.
