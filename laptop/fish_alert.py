#!/usr/bin/env python3
"""Laptop side: prints the rig's status and says "Fish on!" through the laptop speaker.

  uv run --with pyserial --with pyttsx3 fish_alert.py            # auto-detect port
  uv run --with pyserial --with pyttsx3 fish_alert.py /dev/ttyACM0
Close the Arduino Serial Monitor first (only one program can use the port).
"""
import glob, sys
import pyttsx3, serial

args = [a for a in sys.argv[1:] if not a.startswith("--")]
PORT = (args or sorted(glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*")) or ["COM3"])[0]

tts = pyttsx3.init()
tts.setProperty("rate", 170)
ser = serial.Serial(PORT, 115200, timeout=1)
print(f"Listening on {PORT}")

def say(text):
    print(f"  >> {text}")
    tts.say(text)
    tts.runAndWait()

bites = 0
while True:
    line = ser.readline().decode(errors="ignore").strip()
    if not line:
        continue
    if line.startswith("status"):
        print("\r" + line[:110].ljust(110), end="", flush=True)
        continue
    print("\n" + line)
    if line.startswith("BITE"):
        bites += 1
        say("Fish on! Hook set." if bites == 1 else f"Fish on! That's bite number {bites}.")
    elif line.startswith("NO_WATER"):
        say("No water detected. Jigging stopped.")
    elif line == "STATE AUTO_JIG":
        say("Auto jig on.")
