"""End-to-end test without hardware: a simulated board replays clips to the bridge.

Usage: python tests/test_fake_board.py    (Linux or macOS, needs clips in data/)
"""

import os
import pty
import random
import socket
import subprocess
import sys
import threading
import time
import tty
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "laptop"))
from learn import REAL, SIMULATED, load

if not all((load(REAL, "bite"), load(REAL, "rock"), load(SIMULATED, "wave"), load(SIMULATED, "wind"))):
    sys.exit(
        "No clips to replay: this test needs bite and rock in data/real, and wave and wind in data/simulated."
    )
bite = [c for c in load(REAL, "bite") if sum(r[1] for r in c)][-1]
rock = load(REAL, "rock")[-1]
rng = random.Random(1)
wave, wind = rng.choice(load(SIMULATED, "wave")), rng.choice(load(SIMULATED, "wind"))

master, slave = pty.openpty()
tty.setraw(slave)
commands, queue, board = [], [], dict(armed=0, auto=1, moving=0)


def listen():
    """Receive commands from the bridge and update the board state."""
    buffer = b""
    while True:
        buffer += os.read(master, 64)
        while b"\n" in buffer:
            line, buffer = buffer.split(b"\n", 1)
            c = line.decode()
            commands.append(c)
            if c == "ARM":
                board["armed"] = 1
            if c.startswith("AUTO"):
                board["auto"] = int(c[5:])
            if c == "BITE" and board["armed"]:
                board.update(armed=0, moving=60)


def talk():
    """Send samples at 50 Hz and a status line four times a second."""
    i, due = 0, time.monotonic()
    while True:
        tilt, flips, _, water, *_ = queue.pop(0) if queue else (1, 0, 0, 400, 1, 0)
        moving = board["moving"] > 0
        board["moving"] -= moving
        out = f"S {tilt},{flips},{int(moving)},{water},1,{board['armed']}\r\n"
        if i % 12 == 0:
            out += f"status state={'ARMED' if board['armed'] else 'STANDBY'} water={water}(wet) tilt={tilt} pos=0 auto={board['auto']}\r\n"
        os.write(master, out.encode())
        i, due = i + 1, due + 0.02
        time.sleep(max(0, due - time.monotonic()))


def send(command):
    """Send a command through the HTTP endpoint, like the dashboard does."""
    urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/cmd", data=command.encode()))


def check(name, got, want):
    """Print the result of one check and remember failures."""
    print("ok  " if got == want else "FAIL", f"{name}: got {got}, expected {want}", flush=True)
    failed.append(got != want)


with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
failed = []
bridge = subprocess.Popen(
    [sys.executable, str(ROOT / "laptop/bridge.py"), os.ttyname(slave), "--http", str(port)],
    stdout=subprocess.DEVNULL,
)
try:
    for job in (listen, talk):
        threading.Thread(target=job, daemon=True).start()
    time.sleep(6)
    check("board rule switched off, model decides", int(board["auto"] != 0), 0)
    bites = lambda: commands.count("BITE")
    queue += bite
    time.sleep(6.5)
    check("tug while not armed", bites(), 0)
    send("ARM")
    time.sleep(2.5)
    queue += rock
    time.sleep(3.5)
    check("real slow rocking while armed", bites(), 0)
    queue += wave
    time.sleep(3.5)
    check("simulated wave while armed", bites(), 0)
    queue += wind
    time.sleep(3.5)
    check("simulated wind while armed", bites(), 0)
    queue += bite
    time.sleep(8)
    check("tug while armed", bites(), 1)
    queue += bite
    time.sleep(4)
    check("second tug without arming again", bites(), 1)
finally:
    bridge.terminate()
sys.exit(any(failed))
