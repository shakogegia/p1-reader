# P1 Reader

A small Wi-Fi box that plugs into the smart meter's P1 port and gives Home Assistant live electricity and gas usage. The data comes straight from the meter, so it doesn't depend on your energy supplier having an API.

Built with a Wemos D1 mini (ESP8266) running [ESPHome](https://esphome.io/) and its built-in [`dsmr`](https://esphome.io/components/sensor/dsmr.html) component.

**Status:** built and working. The box is printed, and the readings feed Home Assistant's Energy dashboard.

| | |
|---|---|
| ![Render of the closed box with its cable](out/studio-closed.jpg) | ![Render of the open box with the lid beside it](out/studio-open.jpg) |

## The meters

Built for and used with these Dutch smart meters:

- **Electricity:** Landis+Gyr E350, **SMR 5.0** (DSMR 5), single-phase.
- **P1 port:** behind the flap marked **P1 ▼** at the bottom right. Pull it down to reach the socket.
- **Gas:** Flonidan G4SRT, SMR 5.0. It sends its readings to the electricity meter by radio, so the gas comes out of the same P1 port, updated every 5 minutes. Its screen is normally blank (asleep).

SMR 5.0 means the port supplies **5V, up to 250 mA**, and sends a telegram every second at 115200 baud, with the data line inverted.

## Parts

| Part | Notes |
|---|---|
| **D1 mini** (ESP8266-12F, CH340G) | The AZDelivery D1 Mini NodeMCU was used here. Use its male header pins, not the female headers. |
| **RJ12 6P6C cable** | Goobay 50323 was used here. It must be **6P6C**, with all six wires. A 6P4C cable won't work. |
| **4 female Dupont jumpers** | Female-to-male jumpers work too: cut off the male ends. |
| **1 kΩ resistor** | Pull-up on the data line |
| **Heat-shrink** | Small, about 2 mm and 6 mm |
| **10 µF capacitor** | Only if it won't start from the port. Ceramic. |
| **Enclosure** | Printed: [`enclosure.scad`](enclosure.scad), files in [`out/`](out/) |

To keep the D1 mini reusable, **nothing is soldered to it except its header pins**. All the P1 parts, including the resistor, live on the cable. The cable becomes a small P1 adapter that plugs onto the D1's pins with Dupont connectors, and the D1 slides off clean.

## Wiring

Cut the cable about 20–30 cm from one plug and keep the plug end.

**Finding the pins:** the plugs are clear, so read the wire colours through the plug you're keeping, in pin order 1 to 6 (see the drawing below), and write them down. The cut end follows that list. Don't go by the other plug: flat phone cables are often reversed end to end. Then confirm with the voltage check below, so you never need to probe the plug's contacts.

RJ12 pin 1 is on the left when the plug's gold contacts face you, the clip points away and the cable hangs down.

```
   RJ12 plug              contacts facing you,
   ┌──────────────────┐   clip at the back,
   │ 1  2  3  4  5  6 │   cable hanging down
   └────────┬─────────┘
            │ cable
```

```
 P1 cable (from the meter)              Wemos D1 mini
 ─────────────────────────              ─────────────
 pin 1  +5V    ──────┬────────────────── 5V
 pin 2  request ─────┘

 pin 3  GND    ──────┬────────────────── G
 pin 6  GND    ──────┘

 pin 5  data   ──────────────┬────────── RX (GPIO3)
                             │
                           [1 kΩ]
                             │
                             └────────── 3V3

 pin 4  —      not connected (tape it off)
```

**Check before soldering:** plug the cut cable into the meter and measure DC volts between the bare wire ends. Pin 1 to pin 6 should read about **5V** (pin 1 positive), and so should pin 1 to pin 3. If both match your colour list, the list is right. Keep the bare ends apart while it's plugged in.

| P1 pin | Signal | Wire (this cable) | D1 mini |
|---|---|---|---|
| 1 | +5V (max 250 mA) | white | **5V** |
| 2 | Data request | brown | join to pin 1 (+5V), so the meter sends continuously |
| 3 | Data GND | green | **G** |
| 4 | not used | yellow | — |
| 5 | Data (open collector, inverted) | pink | **RX** (GPIO3), with a **1 kΩ pull-up to 3V3** |
| 6 | Power GND | grey | **G** |

The colours were found by measurement on the meter: across the flat cable the wires lie white, brown, green, yellow, pink, grey, and white to grey reads +5V (white positive). Grey and white look alike, so check them in good light.

The pull-up goes to **3V3, never 5V**, because the ESP8266's pins are 3.3V. No transistor is needed: ESPHome inverts the signal (`inverted: true`).

### Header pins and the Dupont adapter

1. **Solder the header pins onto the D1 mini, pointing down**, with the long pins under the board and the component side up. The enclosure expects them that way round.
2. **Thread the cable through the enclosure's cable hole first.** A Dupont housing fits through it on its own, but the plug doesn't.
3. Strip the cut end of the RJ12 cable. **Twist pins 1 and 2 together**, and **pins 3 and 6 together**. Cut pin 4 short and cover it.
4. Solder each wire to the cut end of a female Dupont jumper, then heat-shrink it:
   - pins 1 + 2 → the jumper for **5V**
   - pins 3 + 6 → the jumper for **G**
   - pin 5 → the jumper for **RX**
   - a fourth jumper for **3V3**
5. Solder the **1 kΩ resistor between the RX wire and the 3V3 wire**, right at the joints, and cover it with heat-shrink.
6. **Check the adapter before the D1 goes on:** plug the cable into the meter and measure DC volts at the Dupont connectors. 5V to G should read about **5V**, and 3V3 to G should read **nothing**. The meter can't be harmed by a wiring mistake: its P1 power is limited to 250 mA and the port is isolated from the mains side. The D1 can: 5V on its 3V3 pin, or 5V and G swapped, can destroy it.
7. Push the four Dupont housings onto the D1's pins. On the D1 mini (component side up, USB toward you):
   - **5V** is the right-hand pin nearest the USB, and **G** is next to it
   - **3V3** is the left-hand pin nearest the USB
   - **RX** is second from the far (antenna) end on the right-hand side
8. Put a dab of hot glue or a strip of tape across the housings so they can't creep off the pins.

The 4 wires plus the resistor make a small bundle. Under the board there's a channel between the two header rows for it.

## Enclosure

A two-part printed box, 47 × 31 × 35 mm. It needs no screws or glue, so the D1 mini lifts straight out for reuse.

| | |
|---|---|
| ![Exploded view](out/view-exploded.png) | ![Cutaway](out/view-cutaway.png) |

- **The D1 mini sits component side up, headers pointing down,** with the Dupont connectors hanging under it. Below the board there's 24 mm for the headers, the housings and the wire bend.
- **USB end:** the micro-USB socket under the board drops into a snug pocket in the end wall. A window from outside takes a USB plug, for backup power. A block on the lid presses that end down.
- **Antenna end:** the two corners rest on posts with a lip beyond the board's edge, and two pins on the lid press them down. The antenna end sits away from the wires.
- **Cable:** it enters low through the far end wall and lies on a block. A small cable tie goes through the block's tunnel and around the cable, so a tug on the cable doesn't pull the connectors.
- **Lid:** a 1.6 mm skirt with two 16 mm tapered ridges that click into grooves in the long walls. The ridges catch 0.45 mm, so the lid holds firmly but still pries off by hand.

**Printing:** Bambu A1, 0.4 mm nozzle, PLA (SUNLU PLA Matte profile), no supports.

| Part | Time | Filament |
|---|---|---|
| **Both on one plate (`out/p1-reader.3mf`)** | 37 min | 21 g |
| Base alone (`out/base.3mf`) | 29 min | 16 g |
| Lid alone (`out/lid.3mf`) | 9 min | 4 g |

The base prints standing on its floor, and the lid upside down.

**Sizes:** the board uses standard D1 mini sizes (34.2 × 25.6 mm, matching the AZDelivery listing's 35 × 26), with the USB socket underneath. There's 0.8 mm of room at each side, for the reset button, and 0.8 mm along the length. A shelf under the USB socket carries that end whether or not the socket sticks out past the board edge. The cable hole is sized loose (7.8 × 3.6 mm) to fit most flat 6-wire cables, and the cable tie does the holding. Every size is a parameter at the top of [`enclosure.scad`](enclosure.scad). If something doesn't fit, change it and rebuild with `python3 tools/build.py`.

**3D viewer:** open [`out/viewer.html`](out/viewer.html) in a browser to turn the model around, explode it, cut it in half, or hide the lid or the board. It loads three.js from a CDN, so it needs internet.

**Rebuilding:** `python3 tools/build.py` makes the STLs, sliced 3MFs, renders and viewer. It needs OpenSCAD with the Manifold backend (the `openscad-nightly` snap) and Bambu Studio (the `bambu-studio` snap). The viewer step also needs NumPy. The two studio renders at the top come from `python3 tools/studio.py`, which needs Blender's Python module (`pip install bpy`).

## Power

- The board runs from the port's 5V.
- Some meters can't supply the current spike when an ESP8266 switches on. If it won't start, add a **10 µF** capacitor across 5V and G. Don't use a big electrolytic: charging it can itself stop a weak supply from starting the board.
- If it still restarts, power the D1 mini from a USB charger and connect only pins 3, 5 and 6.

## Firmware

The config is [`p1-reader.yaml`](p1-reader.yaml). It needs a `secrets.yaml` next to it, which git ignores:

```yaml
wifi_ssid: "..."
wifi_password: "..."
ota_password: "..."
ap_password: "..."
p1_reader_api_key: "..."   # 32-byte base64, the ESPHome dashboard generates one
```

If you use the ESPHome dashboard, add these to its own `secrets.yaml` and paste the config in there.

**RX is shared with USB.** Do the first flash over USB with the meter **unplugged**, and send every update after that over Wi-Fi (OTA). The serial log is turned off (`baud_rate: 0`) so it doesn't use the same pin.

## Home Assistant

1. HA discovers the device once it's on Wi-Fi. Add it under ESPHome.
2. **Settings → Dashboards → Energy:**
   - Grid consumption: *Electricity used, low rate* and *Electricity used, normal rate*
   - Gas: *Gas used*
   - Prices: your supplier's per-kWh and per-m³ rates as fixed prices
3. Before closing the cupboard, check the *Wi-Fi signal* sensor. Above −75 dBm is fine.

## References

- [ESPHome `dsmr` component](https://esphome.io/components/sensor/dsmr.html): what this config uses
- [psvanstrom/esphome-p1reader](https://github.com/psvanstrom/esphome-p1reader): for Swedish meters, so its code isn't used here. Its hardware notes apply: no transistor, a pull-up plus `inverted: true`, the D1 mini as the classic board, and the start-up current issue (#121).

## Files

| Path | What |
|---|---|
| `p1-reader.yaml` | ESPHome config |
| `enclosure.scad` | OpenSCAD model of the box. All sizes are parameters at the top. |
| `out/p1-reader.3mf` | Base and lid on one plate, sliced for the Bambu A1 |
| `out/base.*`, `out/lid.*` | Each part alone: STLs, plus 3MFs sliced for the Bambu A1 |
| `out/studio-*.jpg` | Studio renders, closed and open |
| `out/view-*.png` | Technical renders |
| `out/viewer.html` | 3D viewer |
| `tools/build.py` | Rebuilds everything in `out/` except the studio renders |
| `tools/studio.py` | Makes the studio renders |
