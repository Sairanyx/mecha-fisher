# Part 1: Electronics (Person 1)

**Your job:** wire everything to the Arduino. Person 2 tests each part right after you wire it.

**Always unplug the USB cable before changing wires.**

This is what you're building:

![Wiring diagram](img/wiring.svg)

## What you need
- [ ] Arduino UNO R4 Minima + USB-C cable
- [ ] Breadboard + jumper wires
- [ ] Tilt Sensor (small blue board, 3 pins)
- [ ] Rotation Sensor (the knob, 5 pins)
- [ ] Liquid Level Sensor (long blue strip, 3 pins)
- [ ] Red LED + **1 kΩ resistor** (bands brown-black-red; **not** the 33K ones)
- [ ] Stepper motor + ULN2003 driver board (Whadda box)
- [ ] External power for the motor: a 4×AA battery pack or a USB power bank (ask the organisers)

---

## Step 1: Power rails (5 min)
1. Arduino **5V** → breadboard **red (+) rail** on the left side.
2. Arduino **GND** → breadboard **blue (−) rail** on the left side.

All sensors get their power from these two rails.

## Step 2: Tilt sensor (3 min)
| Sensor pin | Goes to |
|---|---|
| VCC | red (+) rail |
| GND | blue (−) rail |
| DOUT (or S) | Arduino **D5** |

→ **Tell Person 2: "Tilt is wired."** They test it before you continue.

## Step 3: Water sensor (3 min)
| Sensor pin | Goes to |
|---|---|
| VCC (or +) | Arduino **D7** ← not the + rail! |
| GND (or −) | blue (−) rail |
| AOUT (or S) | Arduino **A0** |

Use **long wires**, because this sensor ends up clipped to the bowl.
→ **Tell Person 2: "Water is wired."**

## Step 4: Knob (5 min)
Read the labels printed on the knob board.

| Knob pin | Goes to |
|---|---|
| CLK (or SIA) | Arduino **D2** |
| DT (or SIB) | Arduino **D3** |
| SW | Arduino **D4** |
| VCC | red (+) rail |
| GND | blue (−) rail |

→ **Tell Person 2: "Knob is wired."**
If the motor later turns the wrong way when you turn the knob, swap the D2 and D3 wires.

## Step 5: LED (3 min)

![LED legs and the right resistor](img/led-resistor.svg)

1. Put the LED in the breadboard. The **long leg** is +.
2. Long leg → 1 kΩ resistor → Arduino **D6**.
3. Short leg → blue (−) rail.

→ **Checkpoint 0:25:** Person 2 confirms the tilt, water and knob all show values.

## Step 6: Motor (10 min)
1. Plug the motor's white connector into the ULN2003 board (it only fits one way).
2. ULN2003 → Arduino:

| ULN2003 pin | Goes to |
|---|---|
| IN1 | **D8** |
| IN2 | **D9** |
| IN3 | **D10** |
| IN4 | **D11** |

3. Power for the motor:
   - Battery or power bank **+** → ULN2003 **+** (labelled 5–12V)
   - Battery or power bank **−** → ULN2003 **−**
   - **One extra wire from the battery − to the Arduino GND rail.** The motor won't work without it.
4. Leave the small jumper on the ULN2003 board in place.

**No external power?** Connect ULN2003 + to the red (+) rail instead. It works, but slowly,
and if the Arduino restarts every time the motor starts, you need real external power.

→ **Checkpoint 0:45:** Person 2 turns the knob and the motor moves.

## Step 7: Help Person 3 (from 0:45)
- Tape the tilt sensor to the rod tip, with its wires running along the rod.
- Clip the water sensor to the bowl rim. **Only the bottom 1–2 cm goes in the water. The pins stay dry.**
- Tape the wires down so nothing gets pulled out during the demo.

## Example: what "done" looks like
- [ ] Every wire is pushed **all the way** into the breadboard and the Arduino header
- [ ] The red rail only has 5V things on it, and the blue rail only GND things
- [ ] The water sensor's VCC goes to **D7** (not the + rail)
- [ ] The battery − **and** Arduino GND are both on the blue rail
- [ ] The motor wires are taped so a pull can't rip them out
- [ ] Person 2 has seen every sensor change on the laptop

## Wiring summary (photo this!)
```
D2  ← knob CLK/SIA        D8  → ULN2003 IN1
D3  ← knob DT/SIB         D9  → ULN2003 IN2
D4  ← knob SW             D10 → ULN2003 IN3
D5  ← tilt DOUT           D11 → ULN2003 IN4
D6  → 1kΩ → LED + (long leg)
D7  → water sensor VCC    A0  ← water sensor AOUT
5V  → + rail (tilt VCC, knob VCC)
GND → − rail (everything's GND + battery −)
```

## If something doesn't work
| Problem | Check |
|---|---|
| A sensor shows nothing | Is the wire on the right pin? Is it pushed in fully? |
| Water always 0 | Its VCC must be on **D7** |
| Motor buzzes but doesn't turn | Check IN1–IN4 are on D8–D11 in order |
| Arduino restarts when the motor moves | Use external power and check the extra GND wire |
| LED doesn't light | Is the long leg toward D6? Is it the 1 kΩ resistor? |
