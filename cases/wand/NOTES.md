# Rook wand rev2 (Bake's design): result

One model, built in Fission from `gen_rev2.py`: 98 bodies, 12 of them printed, every part placed, every pair clash-checked,
19 renders. Open `out/wand.fission` in Fission; start with `out/06_section.png` and `out/07_exploded.png`.

Read the next section first. The model is complete and clean, but three things did not come out the way the brief hoped.

## Plain statements: not done, not as asked, not verified

1. **It is not tighter than your table layout. It is longer: 217.7 mm along the bend** (120.9 butt to the pointing axis along the
   handle's centre line, plus 96.8 from there to the nose tip). Bounding box 194.5 x 77.0 x 113.6 mm. Why, and what would shorten
   it, is under "Length" below. I did not find a way to get under 200 that keeps everything the brief asks for.
2. **The Waveshare STEP could not be used.** `ImportStep` still crashes Fission's kernel on that file (`bugs/step_import.fission`).
   The board is modelled from Waveshare's dimension drawing instead (PCB 36.37 x 20.32, LCD module 36.28 x 19.39, active area
   32.35 x 17.39, stack 1.45 / 5.05 / 7.55, four M2 standoffs at their drawn positions, USB-C, BOOT / RST).
3. **No Wiimote part was measured, and almost no published dimensions exist** (`ref/dimensions.md`). The caps, membranes, B lever,
   IR window, camera holder, speaker and extension socket are estimates. The wells are plain guides (round bore, flange seat
   under a 1.2 mm shoulder, square seat for the A frame). They are **not** copies of the Wiimote's own locating features: the
   anti-rotation ears of the D-pad and the 1 / 2 buttons, the D-pad's centre pivot and the real B-lever shape are not modelled,
   because I have no numbers for them. Do not print the top deck or the trigger box before measuring the real parts.
4. **Speaker grille and mic port are in the top deck, not in a side wall of the flare.** The side facets are only 11.5 mm high;
   a 21 mm speaker does not fit behind them. The speaker fires up through 13 holes in the left wing beside the screen, the mic
   port is in the right wing.
5. **The cell is removable only by opening the skins** (grip plate, 4 strap screws, belly panel, 2 belly screws, 2 nose screws).
   The grip-plate opening is 27.6 mm wide and the cell is 33. It is on a connector and nothing is glued, but it is not a hatch.
6. **Nothing was sliced or printed.** Print orientation and support notes below are reasoning, not slicer output. Magnet pull,
   the light ring's evenness, screw pilot sizes and the feel of the trigger are untested.
7. **No wires are modelled.** The channels they need are modelled and measured (see "Wires").
8. **Thumb reach is computed from the geometry**, with an assumed knuckle position. Nobody held it.
9. The mass is an estimate: printed volume is exact, the bought parts are per-part guesses.

## Numbers

| | |
|---|---|
| Bounding box | 194.5 long x 77.0 wide x 113.6 high (head level) |
| Length along the bend | 217.7 mm |
| Head | 77 wide at the button panel, 38.7 high (belly to the front edge of the deck), 96 long without the nose; nose 26 long, 36 x 24 at its base |
| Handle | 38.6 wide x 31.9 deep at the top, 38.6 x 22.9 at the butt; 38 deg below the pointing axis |
| Deck (buttons + screen, one plane) | tilted back 12 deg |
| Mass | about 249 g: 113 g printed (91.3 cm3 of PLA, counted solid), 127 g bought parts (cell 70), 8 g wiring |
| Walls | 1.8 everywhere; softened edges R2.2 head, R4.5 handle, R1.6 nose |
| Fasteners | 17 M2 screws (no inserts), 16 magnets 6 x 2 |

Per printed part (volume, mass, box) and the rest: `out/numbers.md`.

### Length: why it is long, and what would shorten it

Two chains both end at the bulkhead (74 mm ahead of the button board's centre):

- on top: button board (30 along) then screen (36.4) then the visor with the USB-C plug path and the bay's top opening;
- underneath: handle, then the trigger box (28), then the bay's contact wall and pogo pins (8), then the module space (14),
  then the bulkhead.

The handle runs 116 below the cell's head end: the cell (95), then 21 for the DAC's jack body (10 long, it cannot overlap the
cell) with the two butt-end strap screws below it. The extension socket (14 deep, EST) fits inside those 21 with 5 to spare.

What would take length out. None of this is modelled, so these are reasoned, not checked:

- Butt: move the two lower strap screws from under the jack to beside the socket. Up to about 5 off the handle; after that the
  socket's depth sets it, so its real depth matters only then.
- Nose tip (13.5 long): set by the camera holder (8 deep, EST) and the 5 mm LED (8.7) behind the 3.8 window. Letting both reach
  back through the ring into the base would take a few mm off.
- Head: the two chains arrive at the bulkhead together, so a shorter bay gains nothing by itself; the visor would have to get
  steeper as well, and its length is what the USB-C plug needs to pass.
- Dropping the bay's top opening would let the bay move back under the screen. Probably the largest saving. I did not model it:
  you asked for both openings.

## Shape

Head and handle are two convex faceted hulls joined and softened with fillets: creases you can see, no sharp edges. Top view: the
handle is parallel-sided (38.6), the head is 77 wide across the button row with clipped rear corners, tapers along two flanks to
46 at the bulkhead, then two stepped nose segments (36 and 31 wide) with the clear ring standing 0.6 proud between them, ending in
the dark IR window. Side view: flat deck tilted back 12 deg, a visor facet dropping from the screen to the nose at 26 deg below the pointing axis, a flat
belly (the bay) 27 mm under the deck, a throat rising behind it to the handle with the trigger in it.

It is drawn from your description only. I did not look at or borrow from any prop or product.

## How it is built, and why a left / right split

**Skin L and Skin R** are the two halves of head and handle together, split on the centre plane. That split suits the angled
handle: each half is a shell with no undercut in the pull direction, the seam runs along the spine and belly where it reads as a
crease, and the halves print seam-down with **no support on any outside face**. Inside, the ledges and bosses hang from the side
walls and will want tree supports, and the side walls are bridges of 28 mm and more. Both are out of sight. Not sliced, so not confirmed.

The halves are not screwed to each other. They are held by:

- the **Handle strap** (under the grip plate): 4 M2x6 into blocks in the skins, two at the neck, two at the butt;
- the **Skeleton**: 2 M2x8 up through the belly (under the belly panel) into its posts;
- the **Nose**: its 2 screws clamp the skins' front walls between the skeleton's bulkhead and the nose base;
- the **Top deck**, which sits in a pocket across both halves.

**Skeleton** (one print, inside the head): a frame under the button board, two side rails, two cross-bars the Waveshare screws to
(4 M2x4 machine screws into its own standoffs), the bulkhead, hangers down to the trigger box, the trigger box (side plates with
the hinge cradles, roof = floor of the wire channel, the switch sits on it), the bay's rear wall with the contact strip, the belly
screw posts, the seats for the belly panel's magnets and two hooks for the nose cable.

How the skins locate on it: by screws only. The skeleton hangs from the top deck (4 screws), the deck sits in a rimmed pocket
across both skins, the two belly screws pull its posts down onto lands in the skins, and the two nose screws pull its bulkhead
against the skins' front wall. I also put a shelf at each end of the deck frame and a rib behind the bulkhead in the skins, but
after the clash fixes both stand 0.2 to 0.3 clear of the skeleton and locate nothing. They are harmless; see "What I would change".

**Top deck**: one flat lid, 2.4 thick, printed face down. Wells for D-pad, A, 1 and 2 with collars underneath, the LCD pocket and
window, the speaker seat and grille, the mic port, two peg holes for the sunshroud, and four bosses that come down to the button
board's corner holes. Four M2x8 go up from under the skeleton frame through the board's corner holes into those bosses: deck,
board and skeleton are one sandwich, and the board is located by its holes as you asked.

**Assembly order**: screen to skeleton; trigger lever into its cradles from below; caps and membranes on the board; deck / board /
skeleton sandwich; handle parts into Skin L; close Skin R (the PCF8575 is captured between the halves); strap; belly screws; nose
with its cable; panels.

### The four magnetic panels

| Panel | Where | Hook | Magnets | Exposes |
|---|---|---|---|---|
| Sunshroud | visor + hood round the screen (7 mm brow) | two pegs into the deck | 2 + 2 on the visor | USB-C, bay from above (16.3 x 22.0 opening) |
| Belly panel | belly facet, 24.5 long, 33.2 wide at the rear, 25.2 at the front | tongue at the front | 2 + 2 at the rear, mates in the skeleton | bay from below (17.7 x 22.5 to 28.2), the 2 belly screws |
| Header cover | spine, just below the deck's rear lip, 41.6 x 24.4 | two tabs at the head end | 2 + 2 at the butt end, mates in the skin | PCF8575 headers |
| Grip plate | finger face, 117 x 27.6, 15 ribs + a finger stop | lip at the butt end | 2 + 2 at the top, mates in the strap | 4 strap screws, the back of the DAC |

Every magnet is at least 36 mm from the speaker's centre (nearest: a visor magnet at 37.5, a belly magnet at 36.1).
Without the sunshroud the head shows a plain visor facet with a rectangular port and two magnet dots (`out/08`, `out/09`).

### Nose

Three prints: **Nose base**, **Light ring (clear)**, **Nose tip**. The base is held by 2 M2x10 driven forward from inside the bay
through the bulkhead and the skins' front wall; with the nose on, no screw shows. The tip and ring are held to the base by one
M2x10 from inside the base. The tip carries the IR window, the 5 mm LED in a printed cradle, the camera on a printed seat beside
it and a baffle wall between them. Electrical disconnect: an 8-way JST-SH in the nose base, cable through a window high on the
left of the bulkhead, then back along the left rail in two hooks, clear of the bay.

**Ring light: its own WS2812, not a light pipe.** The Waveshare's RGB LED is on the LCD side of the PCB about 19 mm from the USB
end, facing up into the deck and roughly 50 mm from the ring; the brief's limit was 15. The WS2812 sits behind the nose base's
front flange and looks into the clear ring through a 7.2 mm hole. It sits low and a little left of centre, so the ring will be brightest at the bottom. How even it looks is untested.

### Bay

Under the visor, ahead of the trigger. Checked by putting test solids in the model and running the clash check on them
(`out/bay_check.txt`):

- **plain free box 13.6 long x 22.4 wide x 15.3 high**;
- plus 13.6 x 15.8 x 8.2 on top of it between the cable hooks (23.5 high in the middle; the USB plug's path is above that);
- plus 11.8 x 22.0 x 1.7 under it, down to the belly panel.

Contacts: 8 pogo pins at 2.54 pitch on the rear wall, pointing forward, tips 8.8 above the belly panel's inside face. Order to be
wired by you: 3V3, VBAT, GND, SDA, SCL, 3 GPIO. A module slides in from below or above and is pressed forward against the
bulkhead by the pins, so the belly panel carries no load. The nose screw heads are at the front, either side, near the top of the box.

### Trigger

The lever pivots on its pegs in two open cradles in the skeleton, 43.5 mm ahead of the board centre; a rib on each skin closes the
cradle from below. It presses a 6 x 6 tact switch on a scrap of protoboard on the trigger-box roof. Swept about the hinge
(`out/trigger_sweep.txt`): free from -0.5 deg (its flange stops on the skin) to the switch plunger, which it meets between 0.5
and 1 deg; nothing else in the way up to 5 deg.

### Wires

The channel past the trigger hinge is the space over the trigger-box roof, between the side plates and rails (24 wide). Its
smallest section is **4.6 high x 24 wide**, where the rear end of the roof comes up under the screen's rear cross-bar. Ahead of
that there is 10 to 15 between the roof and the underside of the Waveshare, and a gate in the top of the bay's rear wall (10 wide
x 5.5 high, right of centre) lets wires through to the contacts and the nose. Behind the roof the space is 13 high. At the neck the handle opens straight into the back of the head
under the button board. The amp is in the head, so what runs up the neck is line level (L, R, GND from the DAC), I2S (BCK, LRCK,
DIN) down, I2C, VBAT / GND / 3V3, rumble and the trigger pair. The 8 button wires go from the board straight down to the PCF8575:
its I2C end is 7 mm from the board's grip-side edge.

## Where every part is

Origin: centre of the button board, on the outside of the deck. X forward, Y left, Z up. "Deck u / v" = along / across the tilted
deck. Handle stations are mm up from the butt.

| Part | Position |
|---|---|
| Button protoboard 70 x 30 | across the head, centred on the origin, its top 6.5 under the deck surface |
| D-pad / A / 1 / 2 | D-pad at v = +21.5 (left); A at centre; 1 at u +6.5, 2 at u -6.5, both at v = -25 (right) |
| Waveshare 1.47B | deck u 16.0 to 52.4 (1 mm ahead of the button board), centred, portrait, USB-C forward; glass 1.0 under the deck surface |
| USB-C mouth | X 54.1, Z +4.0, pointing forward and 12 deg up, under the sunshroud |
| BOOT / RST | reached through a 1.8 mm pinhole in each flank |
| Speaker | left wing, deck u 26.5, v +21.7, 0.5 under the lid |
| PAM8403 | under the speaker, u 16 to 37, v 14.3 to 32.3 |
| INMP441 | right wing, u 24, v -23.5, port 1.2 mm |
| Trigger hinge / switch | hinge X 43.5, Z -20.5; switch X 22.6, Z -17.6 |
| Bay contacts | pin tips at X 54.5, Z -16.4 |
| Nose connector, WS2812 | in the nose base (X 74 to 84) |
| IR LED / camera / window | in the nose tip: LED 7.6 left of centre, camera 7.5 right, window face at X 100.3 |
| LiPo 103395 | in the handle, head end (tabs, leads) at X 1.8, Z -15.6; its connector lies beside it in the back of the head |
| PCF8575 | spine side, stations 70.1 to 102.6, headers up, 0.1 under the header cover |
| Vibration motor | on the spine wall at station 52.5, 7.5 left of centre |
| PCM5102A | finger side under the grip plate, stations 9.5 to 40.9, in the left half; parts face the cell |
| 3.5 mm jack | leaves the **left** side 14.5 above the butt end, usable with the grip plate on |
| Extension socket | in the butt, centred |
| Charging flats | two 8 mm flats, 0.4 deep, on the spine 12 above the butt end, 8 either side of the seam |

The jack is below the little finger for a hand with its index on the trigger. On the left side a right hand's fingertips are near
it and a left hand's palm heel covers it; mirroring the DAC puts it on the right if you prefer.

## Thumb reach

Travel across the deck: D-pad centre to A 21.5; A to 1 or 2 25.8; **D-pad centre to 1 or 2: 47.0 mm**, all of it sideways.

From an assumed thumb knuckle (22 down the spine from the neck, 10 to the hand's side, 6 above the spine):

| | D-pad | A | 1 | 2 |
|---|---|---|---|---|
| right hand | 45 | 34 | 42 | 30 |
| left hand | 35 | 34 | 52 | 44 |

**Plainly: yes, it is a stretch one-handed.** D-pad to A is comfortable. D-pad to 1 / 2 crosses the whole head. A right thumb is
near full reach on the D-pad and has to curl under itself for 2; a left thumb has it the other way round and is over-reaching
for 1. Expect a grip shift or the other hand for 1 / 2. That verdict is my reading of the numbers, not a hand test.

## What is tight

- USB-C plug through the visor opening: 1.3 mm to the lower edge for the largest allowed overmould (12.35 x 6.5).
- Wire channel 4.6 high at its smallest; cell tab top 1.35 under the button board's solder side.
- Speaker: its locating ring leaves only 0.2 of deck between itself and the LCD pocket (too thin to print as a wall; it will
  merge or vanish), and 0.4 to the deck's rim. Amp corner 0.8 from the flank wall.
- Handle: DAC parts 1.0 from the cell; jack 0.2 from the printed floor under the socket and 1.5 past the cell's end; PCF header
  rows 0.7 from the cover ledges.
- Bay contact board 0.1 from the belly screw posts; belly panel's magnet bosses 0.1 under the skeleton.
- Nose: WS2812 board 0.1 above the base's floor; camera holder 0.4 from the tip's right side wall at its front corners.
- Thin spots: 0.9 of wall left under the nail dimple behind the belly panel; 0.7 floor between socket and jack.
- The D-pad and 1 / 2 membranes need their two outer corners clipped 3.5 to 4 mm to clear the deck bosses at the board's corner holes.
- The grip is a 38.6 mm slab because the cell is 33 wide. That is big in a small hand.

## Every EST dimension to measure before printing

Values are what the model uses (`geom.py`).

| Part | Modelled | Affects |
|---|---|---|
| Button board | corner holes 66 x 26 apart, 2.2 dia | deck bosses, skeleton frame |
| Cap stack | board top 6.5 under the deck surface; membrane sheet 1.0, domes 2.2, cap flange 1.0 | all wells; one number moves the whole board |
| D-pad | disc 20, flange 23, 2.0 proud; membrane 23 x 23 | well, collar |
| A | dome 11, frame 15 square, 1.5 proud; membrane 16 x 16 | well, seat |
| 1 / 2 | 8.5 dia, flange 10.8, 13 apart, 1.2 proud; membrane 26 x 13 | wells |
| B lever | 30 x 17, peg span 22, pegs 2.6 dia; profile invented | trigger box, slot, cradles |
| Tact switch | 6 x 6, 4.3 high | lever-to-roof height |
| Speaker | 21 dia x 5.5 | seat, amp position |
| IR window | 26 x 15, 3.8 deep (modelled as a block; the real one is curved) | nose tip |
| Camera in holder | 11 x 11 x 8 deep, adapter board 12.5 x 9.7 | nose tip length |
| Extension socket | 14.5 x 8.5 x 14 deep (depth not found anywhere) | butt, handle length |
| PCF8575 | 32.5 x 21.3, rows 17.8 apart, female headers 8.5 high, tails 1.5 | shelf, lips, header cover height |
| GY-PCM5102 | 31.4 x 17.5; jack 10 x 13 x 4.7 at one end of a **long** edge, barrel 6 dia, 2.5 past the edge | notch, jack hole |
| PAM8403 HW-104 | 21 x 18 x 3 | pocket under the speaker |
| INMP441 | 14 dia x 3, port at its centre | port position |
| Vibration motor | 12.5 dia x 3.5 (your figures). I found nothing on "SEM 8818EB". WiiBrew's photos of the Wiimote's motor (marked SEM 8728) show a closed cylinder I scale at about 12 x 7. The pocket is 9 deep, so either fits | motor stop |
| Cell | 10 x 33 x 95 + 5 of tabs. EEMB lists its LP103395 as 10.3 x 33.5 x 97.0. Thickness and width at those values still fit (1.0 of clearance becomes 0.75 to 0.85). **A 97 long cell does not fit**: the end stop is 0.4 past 95 and the jack 1.5 | rails, end stop, handle length |
| Waveshare | BOOT / RST 7.0 from the USB end; USB shell 1.4 past the PCB; standoffs 2.5 | pinholes, cross-bars |
| Pogo strip | body 2.8, pins 2.1 proud | bay length |
| WS2812 board | 9.6 dia x 2.8 | nose base |
| Magnets | pocket 6.16 x 2.15 | print a test |
| M2 pilot / clearance | 1.6 / 2.3 | print a test |

## Checks run

- **Clash, every pair** (`check.py` -> `out/clash.txt`): 98 bodies, 254 `fission-app interfere` runs, exact B-rep volumes,
  tolerance 0.01 mm3. **Result: no interference.** Earlier passes of the same check found 14 real overlaps; all were fixed and the
  check re-run. 18 pairs crash the kernel as
  built; each was re-checked with the pair turned rigidly (12, 20, 38 or -25 deg about Y), which does not crash and changes no
  volume: all 0.00. No pair is left unchecked. Screws are modelled at thread core diameter so a screw in its pilot is not a hit.
- **Bay** free solids: free (above). **Trigger** sweep: clear (above).
- **One lump each**: every printed part's STL is a single closed surface.
- **Not checked**: assembly paths (that each part can actually be moved into place; for one, the DAC has to tilt out past its
  jack barrel), wall thickness after the fillets, printability.

## Fission bugs

Each file reproduces as given. Export bugs: `fission-app export <file> x.stl`. Interfere bugs:
`fission-app interfere <file> --joint Check --from 0 --to 0 --steps 1 --tolerance 0 --json`.

| File in `bugs/` | What happens |
|---|---|
| `step_import.fission` (+ `.log`) | `ImportStep` of the Waveshare STEP crashes the kernel; nothing to export |
| `hollow_closed_void.fission` | `Combine` Cut of a fully enclosed cavity out of the joined, filleted head + handle crashes |
| `hollow_second_half.fission` | after `Split` on XZ, hollowing the first half works ("Hollow A"), hollowing the second ("Hollow B") crashes |
| `combine_intersect_empty_result.fission` | `Combine` Intersect whose result is empty (cylinder inside a pocket, frame pitched 38 deg) crashes |
| `combine_cut_tool_inside_pocket.fission` | `Combine` Cut where the tool sits in the target's pocket without touching crashes |
| `interfere_coaxial_cylinder_in_pocket_38deg.fission` | **minimal**: a cylinder in a cylindrical pocket, not touching. Crashes at 38 and 45 deg pitch; fine at 0, 12, 30, 90; fine when they overlap. One crash kills the whole run |
| `interfere_*_x_*.fission` (18 files) | the same crash on real pairs: 16 magnet / pocket pairs, the D-pad, 1, 2 and the speaker against the top deck |

Not crashes, but they cost time:

- `render` puts the model above the middle of the frame, and `--target` / `--zoom` did not cure it; `crop.py` trims the PNGs.
- There is no way to ask for a body's bounding box or volume without exporting an STL.
- A body that is a `Mirror` cannot stand alone when its source is suppressed; cavity tools reappear as bodies when the feature
  that consumes them is suppressed.
- There is no `--help`.

## What I would change

1. Measure the Wiimote parts and rebuild the wells, the trigger box and the nose tip to them. Everything else can wait for that.
2. Give the nose base a locating lip on the head's front face; it is positioned by its two screws only. Likewise make the
   skins' shelf and bulkhead rib actually touch the skeleton, so the head lines up before the screws go in.
3. Make the cell a real hatch: a wider grip opening needs a wider handle or a narrower cell.
4. Put a second WS2812 opposite the first, or move it to the top, for an even ring.
5. If the line-level run up the neck picks up noise, move the PAM8403 down beside the DAC and run the speaker pair instead; the
   channel takes either.
6. Round the head more. It is faceted with 2.2 mm softening; a loft would be more organic, but Fission's lofts are always smooth
   and its fillets are all-edges-one-radius, so this was the dependable route.
7. Screw the PCF8575 down once its hole positions are known; it is held by lips and the two skins now.

## Files

- `geom.py` dimensions and frames; `r2lib.py` helpers (facet-plane solids); `gen_rev2.py` the model; `build.sh` runs everything.
- `check.py`, `bay_check.py`, `trigger_check.py`, `report2.py`, `crop.py`.
- `out/`: `wand.fission` plus the variants (`wand_no_shroud`, `open_belly`, `open_header`, `open_grip`, `open_grip_strap`,
  `open_nose`, `open_nose_parts`, `open_deck`, `section`, `section_shells`, `exploded`), the PNGs, `clash.txt`, `bay_check.txt`,
  `trigger_sweep.txt`, `numbers.md`.
- Renders: `01` 3/4 front, `02` 3/4 rear, `03` side, `04` top, `05` underside, `06` centre section with parts (`06b` printed
  parts only), `07` exploded, `08` / `09` sunshroud off, `10` belly panel off, `11` header cover off, `12` grip plate off (`12b`
  strap off too), `13` nose off (`13b` nose shells off, parts left), `14` top deck off, `15` nose, `16` butt.
- `ref/dimensions.md`: what could and could not be found about each part, with sources.
- `bugs/`: the Fission repro files.
