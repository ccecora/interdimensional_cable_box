# Hardware and GPIO wiring

## Parts

| Part | Details |
|---|---|
| Computer | Raspberry Pi Zero W (single-core ARMv6, 512 MB RAM, Wi-Fi 2.4 GHz, Bluetooth) |
| Ports used | **Mini-HDMI** (not micro) → monitor; micro-USB **PWR** for power; micro-USB **USB** (OTG) is the only data port |
| Display | VSDISPLAY 15", panel G150XGE-1000, **1024x768** (4:3), 1000 nits ([listing](https://www.amazon.com/dp/B0BFRF126F)). Mounted **vertically** (portrait), HDMI. Its EDID has generic data: ignore the 26" widescreen size and the 1080p modes it claims |
| Audio | Through HDMI to the monitor, out of the monitor's 3.5 mm aux jack |
| Enclosure | Old PC case. Its front panel header cables (POWER SW, RESET SW, POWER LED+/−, HDD LED) are reused |
| Pi case | Has GPIO labels printed on it: [images/pi-case-gpio-labels.jpg](images/pi-case-gpio-labels.jpg) |
| Front panel leads | Separate plugs for POWER SW, RESET SW, H.D.D LED, POWER LED+, POWER LED−: [images/front-panel-connectors.jpg](images/front-panel-connectors.jpg) |
| Extra parts | 2 × 330 Ω resistors for the LEDs; jumper wires; a soldered wire or header for reset |
| IR receiver | A 38 kHz IR receiver rated for 3.3 V, e.g. Vishay TSOP38238 (2.5–5.5 V). Must run from 3.3 V so its output is safe for GPIO |
| TV remote | Acoyer universal TV remote, SRP9232D (infrared, 2 × AAA, set up by brand code), with the classic channel up/down buttons. Amazon ASIN B0D6GFNFJY ([listing](https://a.co/d/066zszDS)) |

## Wiring plan

Source: [design/pi-panel-circuit.html](design/pi-panel-circuit.html) (open in a browser). The
table below restates it with **physical header pin numbers** and one correction.

| Front panel lead | Pi connection | Physical pin | Notes |
|---|---|---|---|
| POWER SW, side A | GPIO3 (SCL) | **5** | Momentary switch, no polarity. Shorting GPIO3 to GND wakes a halted Pi |
| POWER SW, side B | GND | **6** | |
| RESET SW, side A | RUN | — (not on the 40-pin header) | See "Reset" below |
| RESET SW, side B | GND | any GND | |
| POWER LED+ | GPIO17 → **330 Ω** → LED+ | **11** | LEDs are polarity-sensitive |
| POWER LED− | GND | **14** | |
| HDD LED+ | GPIO22 → **330 Ω** → LED+ | **15** | |
| HDD LED− | GND | **20** (corrected) | **The diagram draws this to pin 18 labelled GND. Pin 18 is GPIO24, not ground** (the case label reads `3V3 oo #24` for pins 17/18). Use pin 20 or any other GND |

Ground pins on the 40-pin header: 6, 9, 14, 20, 25, 30, 34, 39.

With 3.3 V GPIO and 330 Ω, each LED draws roughly 4 mA, well under the per-pin limit
(the diagram quotes 16 mA max per pin).

### Reset

The diagram calls RUN a solder pad. The Zero W has an unpopulated two-hole footprint
labelled **RUN** next to the GPIO header (one hole is RUN, the other ground; verify on your
board). A reset switch can go across those two holes, so the separate GND lead in the
diagram is optional. Resetting a running Pi is an unclean stop that risks SD card
corruption; it's only for a hung system.

### Wiring status

Unknown. Nothing in the conversations confirms the front panel was physically connected.
Check with the user before writing software that assumes it.

## IR remote receiver (planned 2026-12-24)

| Receiver pin | Pi connection | Physical pin |
|---|---|---|
| OUT (signal) | GPIO27 | **13** |
| GND | GND | **9** |
| VS / VCC | 3V3 | **17** |

- Check the receiver's datasheet for its pin order before wiring (TSOP38238, facing the dome:
  OUT, GND, VS). Pin orders differ between parts and modules.
- **Never power it from 5 V**: its output would then put 5 V on a GPIO pin.
- GPIO27 because 3 (power switch), 17 (power LED) and 22 (HDD LED) are taken. Pins 9, 13 and 17
  sit together in the header's odd-numbered column.
- Mount it in or behind the front panel with a clear view of the room; IR doesn't pass through
  solid plastic.
- It draws about a milliamp, so it can't be the cause of the playback restarts (HANDOFF Blocker 3).

Software setup: [pi-setup.md §11](pi-setup.md#11-ir-remote).

## Risks (from the power-button conversation)

**Electrical**
- GPIO is **3.3 V only**. Any 5 V reaching a GPIO pin (miswired front panel, a 5 V pin
  next to the one you meant) can destroy the Pi. Pins 2 and 4 are 5 V, right beside pins 5–6.
- Switch lines have no series resistors; fine for momentary switches to GND, but
  double-check every lead before power-on.
- LED polarity: reversed LEDs just don't light; no damage.
- Shared GND returns: make sure every "GND" lead really lands on a GND pin (see the pin 18
  error above).

**Software**
- GPIO3 only **wakes** a halted Pi by itself. Without shutdown handling, pressing the power
  switch does nothing while running, and people pull the plug instead, which corrupts SD
  cards over time.
- Mechanical switches bounce; one press can register several times. Debounce.
- If the boot-time service is broken, the button silently does nothing.

**Physical**
- A cold or bridged joint on RUN can cause random resets or hold the Pi in reset permanently.
- Someone holding the power button expecting a PC-style hard-off gets nothing; the agreed
  behaviour (below) is graceful shutdown for any press.
- GPIO3 is also I²C SCL. Don't enable I²C on those pins while it is the power button.

## Power button software

**Agreed behaviour:** short press and long press both do a **graceful shutdown**
(`shutdown -h now`). Pressing again while halted wakes the Pi (hardware feature of GPIO3).

**Designed (not written):**

- `power_button.py`: watches GPIO3 (internal pull-up, falling edge), ~200 ms debounce,
  runs `shutdown -h now` once.
- `power-button.service` (systemd, in `/etc/systemd/system/`): starts the script at boot,
  `Restart=always`. Enable with
  `sudo systemctl enable --now power-button.service`.
- Check the GPIO library first: `python3 -c "import RPi.GPIO"`; if missing,
  `sudo apt install python3-rpi.gpio` (or use `python3-gpiozero`).
- The conversation assumed user `pi`. **The real user is `ironhide`**, and `shutdown` needs
  root, so run the service as root or add a narrow sudoers rule.

**Simpler alternative (not discussed with the user; propose it):** add
`dtoverlay=gpio-shutdown` to `/boot/firmware/config.txt`. It defaults to GPIO3, active-low,
and triggers a clean shutdown on press, with no script or service. Combined with GPIO3's
wake-from-halt it gives the whole agreed behaviour.

## LEDs (undecided)

- **Power LED (GPIO17):** on while the Pi runs, off when halted.
- **HDD LED (GPIO22):** user's idea was to "blink during disk activity"; blinking on channel
  change was also floated.

Options worth verifying against the current Raspberry Pi firmware overlay docs before use:
- Power LED: `dtoverlay=gpio-poweroff,gpiopin=17,active_low=1` (pin held high while
  running, dropped at power-off), or `gpio=17=op,dh` in `config.txt` to drive it high from boot.
- HDD LED as real SD activity: remap the activity LED with `dtparam=act_led_gpio=22`
  (moves the on-board ACT LED's function to the front panel).
- Or drive both from software (`tv.sh` or a small service), which is the only way to tie the
  HDD LED to channel changes.
