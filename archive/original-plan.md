# Mecha-Fisher

An automated ice-fishing rig built at **Hardware Tinker Night** (Turku Startup Hub, 7 Dec 2026).

An Arduino UNO R4 Minima jigs a lure with a stepper motor. It refuses to run unless the line is in
water, ignores wind, waves and its own motor wobble, and when a fish bites it trips a spring-loaded
hook-set, flashes the LED and prints `BITE`.

> **Lost? Start here → [team/README.md](team-guides/README.md).** Each of us has a simple step-by-step guide:
> [1 Electronics](team-guides/1-electronics.md) · [2 Code](team-guides/2-code.md) · [3 Build & demo](team-guides/3-build-and-demo.md)

> **Part 2 (current plan):** [1 Hardware](part2-standalone/1-hardware.md) · [2 Eduard, code](part2-standalone/2-eduard-code.md) · [3 Phone and demo](part2-standalone/3-demo.md).
> It uses its own sketch and wiring (the water probe's VCC moves from D7 to 5V), so don't mix it with the `team/` guides.

- **Stage 1** (must work by the decision point): a non-blocking state machine with rule-based bite detection.
- **Stage 2** (next time, not tonight): an on-device TinyML classifier trained in Edge Impulse.

---

## Repo structure

```
mecha-fisher/
├── README.md                 ← this plan
├── team/
│   ├── README.md             ← who does what + checkpoints
│   ├── 1-electronics.md      ← Person 1 step by step
│   ├── 2-code.md             ← Person 2 step by step
│   ├── 3-build-and-demo.md   ← Person 3 step by step
│   └── img/                  ← wiring, rig, hook-set, bite-logic and LED diagrams
├── firmware/
│   ├── ice_jig/
│   │   └── ice_jig.ino       ← old jigging sketch (Stage 1, plus Stage 2 hooks)
│   └── ice_winch/
│       └── ice_winch.ino     ← current: line hangs still, a bite reels it in as fast as possible
├── laptop/
│   ├── fish_alert.py         ← optional: laptop says "Fish on!" when the board reports a bite
│   ├── bridge.py             ← holds the USB port and serves the dashboard on localhost:8000
│   └── sensor_dashboard.html ← live sensors + controls (start/stop, speed, motor, water thresholds)
├── part2/                    ← current plan: trained model + dashboard + motor pull, one guide per person
└── ml/
    └── README.md             ← Stage 2 for next time: Edge Impulse data collection, training, deployment
```

---

## 1. Changes from the original spec

1. **LED resistor: 470 Ω–1 kΩ.** The UNO R4 allows only about 8 mA per pin (the R3 allowed 20 mA), so 220 Ω is too much.
2. **Liquid sensor VCC goes on D7, not 5V.** The probe is powered for 10 ms every 250 ms, which slows corrosion.
3. **One motor, two jobs.** Jigging only turns the shaft **forward** from home. The hook-set turns it
   **90° backward** past home, where an arm knocks the latch. The 28BYJ-48 is too weak to lift a fish,
   so a rubber band powers the rod.
4. **The tilt sensor is a binary ball switch.** For the ML stage we also stream "flips in the last 20 ms",
   and we always record training data with the motor running.
5. **Edge Impulse on the R4 Minima** isn't an official board, but the *Arduino library* export compiles for its
   Cortex-M4. It has 32 KB of RAM, so keep the model small (Spectral Analysis plus a small dense network, int8).
6. **Time box:** Stage 1 must be demo-ready by **1:05** into the sprint. Stage 2 is left for next time.

---

## 2. Bill of materials

| Part | Status |
|---|---|
| Arduino UNO R4 Minima + USB-C cable | ✅ |
| Whadda WPI401: 28BYJ-48 stepper + ULN2003 driver | ✅ |
| Waveshare Tilt Sensor (VCC, GND, DOUT) | ✅ |
| Waveshare Rotation Sensor (encoder + push button) | ✅ |
| Waveshare Liquid Level Sensor (VCC, GND, AOUT) | ✅ |
| Breadboard (ZY-W201), jumper wires | ✅ |
| Red LED + 1 kΩ resistor (E-12 set) | ✅ |
| **External 5 V supply** for the motor (4×AA pack or USB power bank) | ❓ ask the organisers |
| Bowl of water (the "ice hole") | ❓ |
| Ruler or stick (rod), pencil (pivot), rubber bands, paperclip, popsicle stick, bottle cap, string, small weight, tape, hot glue | ❓ recycled materials |

---

## 3. Wiring (pin to pin)

| Module | Module pin | UNO R4 pin | Notes |
|---|---|---|---|
| Rotation sensor | CLK (may say **SIA**) | **D2** | Interrupt |
| | DT (may say **SIB**) | **D3** | Interrupt |
| | SW | **D4** | Uses the internal pull-up |
| | VCC / GND | 5V / GND | |
| Tilt sensor | DOUT / S | **D5** | |
| | VCC / GND | 5V / GND | |
| Liquid level sensor | AOUT | **A0** | 0–1023 |
| | VCC | **D7** | Switched power (anti-corrosion) |
| | GND | GND | |
| LED | + (long leg) | **D6** via 1 kΩ | |
| | − | GND | |
| ULN2003 | IN1, IN2, IN3, IN4 | **D8, D9, D10, D11** | The code drives the coils in the order 8, 10, 9, 11 |
| | + | **External 5 V +** | |
| | − | **External −** and **Arduino GND** | **Shared ground is required** |

Breadboard: put one side rail on Arduino 5V/GND (sensors) and the other on the external motor
supply, with one jumper joining the two ground rails.
With no external supply, run the ULN2003 from the Arduino 5V pin at low speed. If the board resets
when the motor starts, you need the external supply.

---

## 4. Mechanical build

```
  rubber band pulls rod tip UP
        ↓
 [back]=====o pivot================[tip + tilt sensor]
   ↑                                   │ line
 paperclip latch holds rod DOWN        │
   ↑                                   ▼
 popsicle arm on motor shaft      bowl of water ← liquid probe clipped on rim
 bottle-cap spool on same shaft → line runs over rod tip into the water
```

1. **Base:** a cardboard sheet about 30×20 cm, taped next to the bowl.
2. **Rod:** a ruler or stick on a pencil pivot through two cardboard brackets, with the tip over the bowl.
3. **Spring:** a rubber band on the back end, so the tip wants to snap **up**.
4. **Latch:** a paperclip hook holds the rod down.
5. **Motor:** hot-glue it to the base, with a bottle-cap spool on the shaft and a popsicle-stick arm across it.
6. **Arm geometry:** at home the arm sits just beside the paperclip. Forward rotation (jigging) moves it away,
   and a backward 90° turn knocks the paperclip off.
7. **Flexible tip:** a thin plastic ruler or bottle strip, with the tilt sensor taped at its end.
8. **Line:** string from the spool over the tip into the water, with a nut or coin as the lure.
9. **Water probe:** clipped to the bowl rim, bottom 1–2 cm submerged, **pins dry**.
10. **Safety:** keep the Arduino and laptop **at least 30 cm from the water**, and tape the wires along the rod.

---

## 5. Firmware behaviour (`firmware/ice_jig/ice_jig.ino`)

### States
| State | Behaviour | LED |
|---|---|---|
| `STANDBY` | Motor off (gearbox holds position) | Short blip every 10 s |
| `MANUAL_DEPTH` | The knob reels the line up and down to set the depth | Slow blink |
| `AUTO_JIG` | Jig cycle runs, bite detection active | On while the motor moves |
| `BITE_TRIGGERED` | Hook-set swing, then locked in alarm | Fast flash |

### Controls
| Action | Result |
|---|---|
| Turn the knob in STANDBY | Enter MANUAL_DEPTH, move the line |
| Turn the knob in AUTO_JIG | Jig speed 1–10 |
| Short press | STANDBY/MANUAL ↔ AUTO_JIG (**AUTO_JIG only starts if water is detected**) |
| Long press (1.5 s) | Reset to STANDBY from anywhere; the motor returns home so you can re-cock the latch |

### Jig cycle (non-blocking: `millis()` and `AccelStepper.run()`, no `delay()`)
1. **LIFT:** slow wind up, `JIG_STEPS` (600 half-steps ≈ 53°)
2. **PAUSE_TOP:** 0.4–1.1 s (shorter at higher speed)
3. **DROP:** fast unwind back to home
4. **REST:** 2× the pause, then repeat

### Water interlock
The probe is read 4× per second, with hysteresis (wet > 300, dry < 220). If it goes dry during
AUTO_JIG, the motor returns home, the state goes back to STANDBY, and the board prints `NO_WATER`.

### Stage 1 bite rules
- **The motor masks itself:** tilt changes are ignored while the motor moves and for `BLANK_MS` (150 ms) after it stops.
- **Double tap:** `TAP_EDGES` (4) tilt flips within `TAP_WINDOW_MS` (1 s) in a quiet window counts as a bite. That's two separate tugs; a single wobble is only 2 flips, so a wave is ignored.
- **Held pull:** the tip stays off its rest position for `HOLD_MS` (1.2 s) counts as a bite. A wave lets go sooner.
- **A pause waits for a possible bite:** if a tug or pull has started, the pause is stretched (by up to `MAX_EXTEND_MS`, 1.5 s)
  until it's decided, so bites are caught even at speed 10, where the pauses are short.
- Diagram: [team/img/bite-logic.svg](team-guides/img/bite-logic.svg)
- **On a bite:** the board prints `BITE (reason)`, the LED flashes, the motor swings back fast to trip the latch,
  and everything stays locked until a long press.

### Serial messages (115200 baud)
`READY`, `STATE <name>`, `SPEED <n>`, `NO_WATER ...`, `BITE (...)`, plus a `status ...` line every second.

---

## 6. Setup and flashing

```bash
arduino-cli core install arduino:renesas_uno
arduino-cli lib install AccelStepper
arduino-cli compile -b arduino:renesas_uno:minima firmware/ice_jig
arduino-cli board list                                         # find the port, e.g. /dev/ttyACM0
arduino-cli upload  -b arduino:renesas_uno:minima -p /dev/ttyACM0 firmware/ice_jig
arduino-cli monitor -p /dev/ttyACM0 -c baudrate=115200
```
If the upload fails, **double-tap RESET** (the L LED pulses) and upload again.

Live dashboard for the winch (`firmware/ice_winch`): arm, pull, stop, speed in RPM, reel length, direction, move the line, water thresholds:
```bash
uv run --with pyserial laptop/bridge.py      # then open http://localhost:8000 in any browser
```
The bridge holds the USB port and reconnects by itself after an upload. (Opening the HTML file directly
uses Chrome's Web Serial instead, which kept losing the UNO R4 on Linux.) `#demo` on the file shows fake data.

Optional laptop alert, which says "Fish on!" through the laptop speaker (close the Serial Monitor first, because only one program can hold the port):
```bash
uv run --with pyserial --with pyttsx3 laptop/fish_alert.py
```

---

## 7. Bring-up checklist (one thing at a time)

| # | Test | Pass | If it fails |
|---|---|---|---|
| 1 | USB only, upload | `READY` + `status` every second | Double-tap RESET, re-upload |
| 2 | Probe dry, then wet | `water=` jumps from ~0 to 300+, `(dry)`→`(wet)` | Adjust `WATER_ON`/`WATER_OFF` |
| 3 | Tilt the sensor by hand | `tilt=` flips 0↔1 | Check D5 |
| 4 | Turn the knob | `STATE MANUAL_DEPTH`, the motor moves | Wrong direction: swap D2/D3. Too slow: `ENC_DIV` = 2 |
| 5 | Press with the probe dry | `NO_WATER` | That's the interlock working |
| 6 | Press with the probe wet | `STATE AUTO_JIG`, cycle runs | Check the motor power and the shared GND |
| 7 | Turn the knob while jigging | `SPEED n` | |
| 8 | Double-tap the tip during a pause | `BITE`, fast flash, arm swings back | Tune section 8 |
| 9 | Long press | `STATE STANDBY`, motor home | |
| 10 | (optional) `fish_alert.py` running | Laptop says "Fish on!" on a bite | Close the monitor first |

---

## 8. Tuning (constants at the top of the sketch)

| Constant | Default | Change when |
|---|---|---|
| `WATER_ON` / `WATER_OFF` | 300 / 220 | Set ON halfway between the dry and wet readings, and OFF about 80 below it |
| `JIG_STEPS` | 600 | The lure moves too little or too much (4096 = one turn) |
| `HOOKSET_STEPS` | −1024 | The arm doesn't reach the latch (try −1400) |
| `BLANK_MS` | 150 | The motor's wobble causes false bites: raise it to 250–300 |
| `TAP_EDGES` | 4 | Real tugs are missed: try 3. Waves trigger bites: try 6 |
| `TAP_WINDOW_MS` | 1000 | Tugs are slower than 1 s apart: raise it |
| `HOLD_MS` | 1200 | Steady pulls take too long to count: lower it. Waves trigger bites: raise it |
| `MAX_EXTEND_MS` | 1500 | The jig stalls too long while the rod is rocked: lower it (keep it above `HOLD_MS`) |
| `ENC_DIV` | 4 | One click feels like ½ step or 2 steps |

---

## 9. Stage 2: TinyML (next time)

Not part of tonight's build. The firmware keeps the hooks (`OUTPUT_MODE 1`, `USE_EI`) so it can be added later.

Full steps are in **[edge-impulse-plan/README.md](edge-impulse-plan/README.md)**. In short: stream CSV at 50 Hz, then record
`NORMAL_JIG`, `WIND_OR_WAVE` and `FISH_BITE` with the motor running. Train Spectral Analysis plus
Classification with a 2 s window, export it as an Arduino library, and enable `USE_EI`. A `FISH_BITE`
score above 0.80 fires the hook-set.

---

## 10. Timeline and roles

See **[team/README.md](team-guides/README.md)**: three parts (Electronics, Code, Build & demo), with
checkpoints at 0:25, 0:45, 1:05 (full test in the bowl), 1:40 (feature freeze) and 1:50 (rehearsal).

---

## 11. Demo script (60 s)

1. **0:00** "Ice fishing means hours of jigging in the freezing cold. Mecha-Fisher does it for you."
2. **0:10** Lift the probe out of the water and press: *no water, no jigging*. Put it back.
3. **0:20** Press: it jigs. Turn the knob: the speed changes live.
4. **0:30** Rock the rod and blow on it: nothing happens. "Wind and waves are ignored."
5. **0:40** Two sharp tugs: the LED flashes, the latch trips, and the rod snaps up.
6. **0:50** "It runs entirely on a €20 board, with no internet, which matters on a frozen lake with no signal."

Prize targets: **Best Engineering**, **"Could be a startup"**, and **Best Failure** if the rod launches across the room.

---

## 12. Risks and fallbacks

| Risk | Fallback |
|---|---|
| No external power | Arduino 5V pin, low jig speed |
| The latch is unreliable | Drop the rubber band; the hook-set becomes a fast spool wind |
| The tilt sensor is noisy | Stiffen the tip, raise `BLANK_MS` |
| Encoder clicks are erratic | `ENC_DIV` = 2, check SIA→D2 and SIB→D3 |
| Water near the electronics | Keep everything at least 30 cm away, tape the probe pins |

## 13. Troubleshooting

- **No serial port:** charge-only cable, so swap it.
- **Permission denied on `/dev/ttyACM0`:** run `sudo usermod -aG uucp $USER`, then log out and back in (Arch).
- **Motor buzzes but doesn't turn:** check the IN1–IN4 order (the code uses 8, 10, 9, 11).
- **Board resets when the motor starts:** use the external supply and check the shared GND.
- **Water always reads 0:** the probe VCC must go to **D7**.
- **`fish_alert.py` says the port is busy:** close the Serial Monitor.

## Status

- The firmware before the latest fixes compiled for `arduino:renesas_uno:minima` in both `OUTPUT_MODE 0` and `1`
  (17% flash, 12% RAM). It hasn't been run on hardware yet.
- The `USE_EI` path can only be compiled once the Edge Impulse library has been exported.
