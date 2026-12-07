# Part 2: Code (Person 2)

**Your job:** upload the code, test each part as soon as Person 1 wires it, tune the numbers,
and (if there's time) do the AI upgrade.

The code is in `firmware/ice_jig/ice_jig.ino`. You don't need to write new code, only change
the numbers at the top.

---

## How the program works

```mermaid
stateDiagram-v2
    [*] --> STANDBY
    STANDBY --> MANUAL_DEPTH: turn knob
    STANDBY --> AUTO_JIG: short press (water OK)
    MANUAL_DEPTH --> AUTO_JIG: short press (water OK)
    AUTO_JIG --> STANDBY: short press, or water lost
    AUTO_JIG --> BITE_TRIGGERED: bite detected
    BITE_TRIGGERED --> STANDBY: long press (1.5 s)
```

In AUTO_JIG the motor repeats **LIFT → PAUSE → DROP → REST**. The code only listens for bites
during PAUSE and REST, when the motor is still:

![How the code decides wave or bite](img/bite-logic.svg)

## Step 1: Install (10 min, do this first)

**Option A, Arduino IDE (easiest):**
1. Install Arduino IDE 2 from arduino.cc.
2. Boards Manager → search **"UNO R4"** → install **Arduino UNO R4 Boards**.
3. Library Manager → search **"AccelStepper"** → install.
4. Open `firmware/ice_jig/ice_jig.ino`.
5. Tools → Board → **Arduino UNO R4 Minima**, Tools → Port → the one that appears when you plug it in.

**Option B, command line:**
```bash
arduino-cli core install arduino:renesas_uno
arduino-cli lib install AccelStepper
```

## Step 2: First upload (5 min, the Arduino only needs USB)
- IDE: click **Upload** (→), then open **Serial Monitor** at **115200** baud.
- Command line:
  ```bash
  arduino-cli upload  -b arduino:renesas_uno:minima -p /dev/ttyACM0 firmware/ice_jig
  arduino-cli monitor -p /dev/ttyACM0 -c baudrate=115200
  ```

✅ You should see `READY: STANDBY...` and then a line like this every second:
```
status state=STANDBY water=0(dry) tilt=0 speed=5 pos=0
```
❌ Upload fails? **Quickly press the RESET button twice** (the little L light starts pulsing), then upload again.

## Step 3: Test each part as Person 1 wires it

| When Person 1 says | You do | You should see |
|---|---|---|
| "Tilt is wired" | Tilt the sensor by hand | `tilt=` changes between 0 and 1 |
| "Water is wired" | Dip the strip in a glass of water | `water=` jumps up, `(dry)` → `(wet)` |
| "Knob is wired" | Turn the knob | `STATE MANUAL_DEPTH` appears |
| (LED wired) | Watch it | A short blink every 10 s in STANDBY |

**Write down the water numbers:** dry = ____, wet = ____ (you need them in Step 5).

## Step 4: Test the motor (after Person 1's Step 6)

| Do | You should see |
|---|---|
| Turn the knob | The motor turns, and `pos=` changes |
| Press the knob, **sensor dry** | `NO_WATER` (good, the safety check works) |
| Press the knob, **sensor in water** | `STATE AUTO_JIG`, and the motor goes slowly up, pauses, drops fast, rests, and repeats |
| Turn the knob while jigging | `SPEED 1` … `SPEED 10` |
| Flick the rod tip twice quickly (two separate taps) while the motor pauses | `BITE (double tap)`, the LED flashes fast, and the motor swings backward |
| Flick the tip **once** while the motor pauses | Nothing. One wobble counts as a wave |
| **Hold** the knob for 2 seconds | `STATE STANDBY`, and the motor goes back home |

## Example: a good test run in the Serial Monitor
Your numbers will be different. This is the order things should appear in:
```
READY: STANDBY. Turn knob = set depth, press = auto-jig, hold = reset
status state=STANDBY water=12(dry) tilt=0 speed=5 pos=0
STATE MANUAL_DEPTH                      ← you turned the knob
status state=MANUAL_DEPTH water=12(dry) tilt=0 speed=5 pos=384
NO_WATER: lower the probe into the water first   ← pressed while dry: good!
status state=MANUAL_DEPTH water=415(wet) tilt=0 speed=5 pos=384
STATE AUTO_JIG                          ← pressed while wet
SPEED 6                                 ← turned the knob while jigging
status state=AUTO_JIG water=418(wet) tilt=1 speed=6 pos=212
BITE (double tap)                       ← two quick tugs during a pause
STATE BITE_TRIGGERED
STATE STANDBY                           ← long press
```

## Step 5: Tune the numbers (top of the file, then upload again)

| Number | Start | Change it when |
|---|---|---|
| `WATER_ON` | 300 | Set it halfway between your dry and wet numbers |
| `WATER_OFF` | 220 | Set it about 80 lower than `WATER_ON` |
| `JIG_STEPS` | 600 | The line moves too little (raise it) or too much (lower it) |
| `HOOKSET_STEPS` | -1024 | The arm doesn't knock the latch: try -1400 |
| `BLANK_MS` | 150 | You get bites while nobody touches it: try 250 or 300 |
| `TAP_EDGES` | 4 | Real tugs aren't detected: try 3. Waves cause bites: try 6 |
| `TAP_WINDOW_MS` | 1000 | Your two tugs are slower than 1 s apart: raise it |
| `HOLD_MS` | 1200 | A steady pull takes too long to count: lower it. Waves cause bites: raise it |
| `ENC_DIV` | 4 | One knob click feels too small or too big: try 2 |

Change one number at a time, then upload and test again.

→ **Checkpoint 1:05:** a full test in the bowl with Person 3. If everything works, go to Step 6 (AI).
If not, keep fixing; the AI part is optional.

## Step 6: AI upgrade (only if Step 5 works at 1:05)
Do this together with Person 3. They make the movements, you handle the laptop.
Full instructions: [../ml/README.md](../ml/README.md). Short version:
1. Install the tool: `npm install -g edge-impulse-cli`, and make a free account on edgeimpulse.com.
2. At the top of the code, set `#define OUTPUT_MODE 1` and upload. The board now streams numbers.
3. Close the Serial Monitor, run `edge-impulse-data-forwarder --frequency 50`, name the values `tilt,edges,phase,water`.
4. On the website, record 10-second clips while the motor jigs:
   - `NORMAL_JIG`: nobody touches it (about 3 min in total)
   - `WIND_OR_WAVE`: Person 3 slowly rocks the rod or blows on it (about 3 min)
   - `FISH_BITE`: Person 3 tugs the line sharply (about 3 min, lots of tugs)
5. Train with a 2000 ms window and Spectral Analysis plus Classification, then export an **Arduino library**.
6. Install the zip, set `OUTPUT_MODE 0`, uncomment `#define USE_EI`, fix the `#include` name, and upload.

**At 1:40: stop, and save the code that works.** If the AI part misbehaves, comment out `USE_EI` again.

## Optional: laptop says "Fish on!"
```bash
uv run --with pyserial --with pyttsx3 laptop/fish_alert.py
```
Close the Serial Monitor first, because only one program can use the USB port.

## If something doesn't work
| Problem | Fix |
|---|---|
| No port appears | Try the other USB cable; it may be charge-only |
| "Permission denied" (Linux) | `sudo usermod -aG uucp $USER`, then log out and back in |
| Upload hangs | Double-press RESET, upload again |
| Gibberish in the monitor | Set the baud rate to 115200 |
| "Port busy" | Close the other program that uses the port (monitor or script) |
