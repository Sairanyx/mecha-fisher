# Person 1: Hardware

**Your job:** wire two sensors and a button, then add the motor last.

**Sensors we use:** a tilt switch and a water probe. **There is no accelerometer.**
The tilt switch only says 0 or 1 ("tipped" or "not tipped"). It can't measure an angle or how hard the pull is.

## 1. Wire it (0–15 min)

Photograph the old wiring first. **Unplug USB and motor power before you move any wire.**

| Part | Pin | Goes to |
|---|---|---|
| Tilt switch | DOUT | **D5** |
| | VCC / GND | 5V / GND |
| Water probe | AOUT | **A0** |
| | VCC / GND | **5V** / GND |
| Button (or the knob's SW pin) | one side | **D4** |
| | other side | GND |

- **This changed:** the probe's VCC used to be on D7. Take that wire off D7 and put it on 5V. Never connect 5V to D7.
- If you use the knob as the button, also connect its GND.
- If your "humidity sensor" measures **air**, keep it dry and don't use it here. You need the probe that touches water.

Leave the motor unplugged for now.

## 2. Check the sensors (15–30 min)

1. Open `rod/rod.ino` in Arduino IDE. Choose the board **Arduino UNO R4 Minima** and its port. Upload.
2. Open Serial Monitor at **115200**. You should see lines like this:

   ```
   0,0,0,450,1,0
   tilt, flips, motor moving, water, wet, armed
   ```
3. Tip the switch: the first number changes.
4. Dip the probe: the fourth number goes up. Write it down: dry = ____, wet = ____
5. In the sketch, set `WET` a bit above the middle of those two numbers and `DRY` a bit below it. Upload again.
6. Tape the tilt switch to the rod tip. Tug the line: tilt must change, then go back.

**Close Serial Monitor and tell Eduard: "Sensors are ready."** Don't move the sensor after this.

If tilt never changes, turn the switch a little so it sits close to its tipping point.

## 3. Test the button, motor still off (30–70 min)

Eduard runs the program with `--enable-pull`.

| You do | You should see |
|---|---|
| Press the button, probe **dry** | Nothing. The board's L light stays off |
| Press the button, probe **wet** | The L light turns on: it's **armed** |
| Wait 3 seconds, then tug twice quickly | Screen says `Possible bite`, then `Board NO_MOTOR`. The light goes off |

`NO_MOTOR` is correct here. Don't connect the motor until this works.

## 4. Add the motor (70–105 min)

1. Unplug everything. Plug the motor into the ULN2003 driver board.
2. IN1, IN2, IN3, IN4 → **D8, D9, D10, D11**.
3. Driver + → separate **5 V supply**. Driver − → the supply's − **and** Arduino GND.
4. In the sketch, set `MOTOR = true` and upload.
5. Test with **no line on the spool**. Repeat the armed test: you should see `START`, the shaft turns **twice** with a short pause, then `DONE`. For one pull only, set `PULLS = 1`.
6. While it turns, check that each of these stops it: pressing the button, taking the probe out of the water, Eduard stopping the program.
7. Only then add the line, with some slack.

Wrong direction? Change `STEPS = 1024` to `-1024`. Buzzing without turning? Check power and the IN1–IN4 order.

## Safety

- Keep the Arduino, driver, power and laptop away from the water. Only the probe's sensing area gets wet.
- No hook. Keep fingers and hair away from the spool.
- Anything strange: pull the motor's power first.
- If the motor is unreliable at minute 90, unplug it. The alert alone is a complete demo.

**Minute 105: stop changing things.**
