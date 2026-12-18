# Person 2: Eduard, code

**Your job:** read the board, show the alert, and choose the detector that works best.

**What you get from the board:** tilt (0 or 1), number of flips, and water level. **There is no accelerometer**, so there is no angle or force data.

Run everything from inside the `part2` folder.

## 1. Install (0–15 min)

```bash
uv venv --python 3.12
source .venv/bin/activate
uv pip install -r requirements.txt
python check.py
```

The last line should say `Synthetic pipeline passed`. That only proves the code runs, not that it detects bites.

No uv? Use `python3 -m venv .venv`, activate it, then `pip install -r requirements.txt`.

## 2. See it without the board

```bash
python run.py --sim --lan
```

Open http://127.0.0.1:8000. A fake bite appears after about 9 seconds. Stop with **Ctrl+C**.

This is our team's dashboard, connected to the model. There's also a small phone page at http://127.0.0.1:8000/phone.
Don't use **Connect to Arduino** in `laptop/sensor_dashboard.html` at the same time: only one program can use the USB port, and that page needs the old sketch.

## 3. Connect the real board (15–30 min)

Wait for Person 1 to say "Sensors are ready" and **close Serial Monitor**. Only one program can use the port.

```bash
ls /dev/ttyACM*
python run.py --port /dev/ttyACM0 --lan
```

Use the port from the first command. (On Windows it looks like `COM5`; find it in Arduino IDE under Tools → Port.)

Check that:
- [ ] the page says **USB live**
- [ ] dipping the probe changes Dry to Wet
- [ ] tugging the line moves the tilt trace
- [ ] two quick tugs give **Possible bite!**

The checklist on the page ticks itself as each test passes.

This is **rules mode**: 4 flips within 1 second is a possible bite. It's our backup if the model isn't good enough.

## 4. Train the model (30–70 min)

Finish step 3 first. Motor power off, probe wet, and don't move the sensor.

```bash
python learn.py collect --port /dev/ttyACM0 --rounds 10
```

Press Enter, wait for **GO**, and Person 3 does the movement for 2 seconds:

| Prompt | Movement |
|---|---|
| idle | Nothing |
| rock | One slow down and up |
| flutter | Light shaking from the side |
| handling | Gently move the handle |
| bite | Two quick tugs on the line |

If `bite` clips always say `Flips 0`, the sensor missed them. Ask Person 1 to adjust it, then start again.

```bash
python learn.py train
python run.py --port /dev/ttyACM0 --lan --model rod.pkl
```

In the table it prints, rows are what really happened and columns are the guess:
- disturbance guessed as bite = **false alarm**
- bite guessed as idle = **missed fish**

**Minute 70:** if there are many false alarms, go back to rules mode.

## 5. Let it pull the line (70–105 min)

Only with Person 1 next to the rig. Use **one** of these:

```bash
# with the model (main plan)
python run.py --port /dev/ttyACM0 --lan --enable-pull --model rod.pkl

# backup: rules only
python run.py --port /dev/ttyACM0 --lan --enable-pull
```

With the model, it only pulls when the model is **at least 90% sure, twice in a row**. Too strict? Add `--certainty 0.8`.

1. Person 1 presses the button. The page says **ARMED**.
2. Wait 3 seconds, then tug twice.
3. The motor pulls twice and disarms. Wait about 6 seconds and press the button again for the next try.

## If something breaks

| Problem | Fix |
|---|---|
| Port busy | Close Serial Monitor or the other program |
| Permission denied | `sudo usermod -aG uucp $USER`, then log out and in |
| Page says Offline | Check the USB cable, the port and that `rod/rod.ino` is uploaded |
| Stuck on "settling" | Keep the probe wet and the motor still for 2 seconds |
| Stuck on "dry" | Ask Person 1 to check the probe and the `WET` number |

Want the bite counter at 0 for the demo? Stop the program and rename `rod.db`.

**Minute 105: stop editing code.**
