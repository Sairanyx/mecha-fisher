"""USB bridge, bite detector and dashboard server.

Usage:
  python laptop/bridge.py            detect the board and serve http://localhost:8000
  python laptop/bridge.py --rules    use the rule on the board instead of the model

Only one program can hold the serial port, so close the Serial Monitor first.
The bridge reconnects by itself after an upload or a replug.

HTTP endpoints:
  GET  /        dashboard
  GET  /events  board output and model predictions (Server-Sent Events)
  POST /cmd     one command for the board, such as ARM or TURNS 1.5
"""

import argparse
import csv
import glob
import json
import pathlib
import queue
import sqlite3
import threading
import time
from collections import deque
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import serial
from learn import MODEL, REAL, ROOT, features, parse, train

HERE = pathlib.Path(__file__).resolve().parent
PAGE = HERE / "sensor_dashboard.html"
FONTS = {f"/fonts/{f.name}": f for f in (HERE / "fonts").glob("*.woff2")}
WINDOW = 100  # samples per prediction: 2 s at 50 Hz
PREDICT_EVERY = 12  # samples between predictions
HITS_NEEDED = 2  # predictions in a row that must be a bite
COOLDOWN = 4  # seconds to ignore bites after one was found
MAX_GAP = 0.3  # seconds without data before the window is discarded
COUNTDOWN = 3  # seconds before a recording starts

_p = argparse.ArgumentParser()
_p.add_argument("port", nargs="?")
_p.add_argument("--rules", action="store_true", help="use the rule on the board instead of the model")
_p.add_argument("--certainty", type=float, default=0.9, help="bite chance needed, 0-1")
_p.add_argument("--http", type=int, default=8000)
ARGS = _p.parse_args()
PORT_ARG, HTTP_PORT = ARGS.port, ARGS.http

clients: list[queue.Queue] = []
clients_lock = threading.Lock()
ser = None
ser_lock = threading.Lock()


def broadcast(line: str):
    """Send one line to every open dashboard."""
    with clients_lock:
        for q in clients:
            q.put(line)


class Detector:
    """Finds bites in the 50 Hz samples, records training clips and logs events to data/rod.db."""

    LABELS = ("idle", "bite")

    def __init__(self):
        self.db = sqlite3.connect(ROOT / "data/rod.db")
        self.db.execute("create table if not exists events(ts text, event text, score real)")
        self.db.execute(
            "create table if not exists trials(ts text, label text, file text, flips int, water int, kept int)"
        )
        self.trials, self.rejected = REAL, ROOT / "data/rejected"
        self.trials.mkdir(parents=True, exist_ok=True)
        self.rejected.mkdir(exist_ok=True)
        self.model = self.info = None
        self.probs = None
        if not ARGS.rules:
            import joblib

            self.model = joblib.load(MODEL)
            f = MODEL.with_name("results.json")
            self.info = json.loads(f.read_text()) if f.exists() else None
        self.window = deque(maxlen=WINDOW)
        self.n = self.hits = 0
        self.last = self.cool = 0.0
        self.armed = False
        self.chance = None
        self.rec, self.note = None, "Click a button to record a clip."

    @staticmethod
    def now():
        """Local time as an ISO 8601 string."""
        return datetime.now().astimezone().isoformat(timespec="seconds")

    def reset(self):
        """Discard the current window."""
        self.window.clear()
        self.hits = 0
        self.chance = self.probs = None

    def request(self, what, wet):
        """Start a recording, or undo the last one."""
        if self.rec:
            return
        if what == "undo":
            old = self.db.execute(
                "select rowid,label,file from trials where kept=1 order by rowid desc limit 1"
            ).fetchone()
            if old:
                f = self.trials / old[2]
                if f.exists():
                    f.rename(self.rejected / old[2])
                self.db.execute("update trials set kept=0 where rowid=?", (old[0],))
                self.db.commit()
                self.note = f"Removed the last {old[1]} clip."
        elif not wet:
            self.note = "Not recorded: put the probe in water first."
        else:
            self.rec = dict(label=what, go=time.monotonic() + COUNTDOWN, rows=[])

    def record(self, row, now, gap):
        """Add a sample to the running recording and save the clip when it is complete."""
        r = self.rec
        if now < r["go"]:
            return
        r["rows"].append(row)
        if gap or row[2] or not row[4]:
            self.note = "Not saved: signal lost, motor moving or probe dry. Try again."
            self.rec = None
        elif len(r["rows"]) == WINDOW:
            name, flips = f"{r['label']}_{time.time_ns()}.csv", sum(x[1] for x in r["rows"])
            with (self.trials / name).open("w", newline="") as f:
                csv.writer(f).writerows(r["rows"])
            self.db.execute(
                "insert into trials values(?,?,?,?,?,1)",
                (self.now(), r["label"], name, flips, round(sum(x[3] for x in r["rows"]) / WINDOW)),
            )
            self.db.commit()
            self.note = f"Saved {r['label']}: {flips} flips."
            if r["label"] == "bite" and not flips:
                self.note += " The sensor missed the tugs: undo and try again."
            self.rec = None
            self.reset()

    def sample(self, row):
        """Process one sample. Returns True when the line should be reeled in."""
        now = time.monotonic()
        gap = now - self.last > MAX_GAP
        self.last = now
        _, _, moving, _, wet, armed = row
        if gap or moving or not wet or armed != self.armed:
            self.reset()
        self.armed = armed
        while requests:
            self.request(requests.popleft(), wet)
        if self.rec:
            self.record(row, now, gap)
        if wet and not moving and now >= self.cool:
            self.window.append(row)
        self.n += 1
        fire = False
        if self.n % PREDICT_EVERY == 0:
            if self.model is not None and len(self.window) == WINDOW:
                p = self.model.predict_proba([features(self.window)])[0]
                self.probs = {str(k): round(float(v), 3) for k, v in zip(self.model.classes_, p)}
                self.chance = self.probs["bite"]
                self.hits = self.hits + 1 if self.chance >= ARGS.certainty and not self.rec else 0
                if self.hits >= HITS_NEEDED:
                    self.db.execute(
                        "insert into events values(?,?,?)", (self.now(), "Possible bite", self.chance)
                    )
                    self.db.commit()
                    broadcast(
                        f"MODEL: bite, {self.chance:.0%} sure"
                        + ("" if armed else " (not armed, so no reel-in)")
                    )
                    fire = bool(armed)
                    chance, probs = self.chance, self.probs
                    self.reset()
                    self.chance, self.probs = chance, probs
                    self.cool = now + COOLDOWN
            broadcast(
                "model "
                + json.dumps(
                    dict(
                        on=self.model is not None,
                        chance=self.chance,
                        probs=self.probs,
                        certainty=ARGS.certainty,
                        bite=now < self.cool,
                        info=self.info,
                        note=self.note,
                        rec=self.rec
                        and dict(label=self.rec["label"], left=max(0, round(self.rec["go"] - now, 1))),
                        clips=dict(
                            self.db.execute(
                                "select label,count(*) from trials where kept=1 group by 1"
                            ).fetchall()
                        ),
                    )
                )
            )
        return fire


requests: deque = deque(maxlen=1)  # recording requests, handled in the serial thread


def find_port():
    """Return the given port, or the first Arduino-like one."""
    if PORT_ARG:
        return PORT_ARG
    ports = sorted(glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*"))
    return ports[0] if ports else None


def serial_loop():
    """Keep the board connected, feed the detector and forward board output."""
    global ser
    detector = Detector()
    auto = "auto=0" if detector.model is not None else "auto=1"
    while True:
        path = find_port()
        if not path:
            time.sleep(1)
            continue
        try:
            s = serial.Serial(path, 115200, timeout=0.5)
        except serial.SerialException as e:
            broadcast(f"#error {e}")
            time.sleep(2)
            continue
        with ser_lock:
            ser = s
        print(f"connected to {path}")
        broadcast(f"#connected {path}")
        buf = b""
        try:
            while True:
                buf += s.read(s.in_waiting or 1)
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    text = line.decode(errors="replace").strip()
                    if text.startswith("S "):
                        row = parse(text[2:])
                        if not row:
                            continue
                        if row[1]:
                            broadcast(text)  # the dashboard only needs samples with a flip
                        if detector.sample(row) and s.in_waiting < 500:
                            with ser_lock:
                                s.write(b"BITE\n")
                        continue
                    # keep exactly one detector active: the model here, or the rule on the board
                    if text.startswith("status ") and "auto=" in text and auto not in text:
                        with ser_lock:
                            s.write(auto.replace("=", " ").upper().encode() + b"\n")
                    broadcast(text)
        except (serial.SerialException, OSError):
            pass
        with ser_lock:
            ser = None
        try:
            s.close()
        except Exception:
            pass
        print("board disconnected, waiting for it to come back")
        broadcast("#disconnected")
        time.sleep(1)


class Handler(BaseHTTPRequestHandler):
    """Serves the dashboard, the event stream and the command endpoint."""

    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path in ("/", "/index.html", "/sensor_dashboard.html"):
            body = PAGE.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path in FONTS:
            body = FONTS[self.path].read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "font/woff2")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/events":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            q: queue.Queue = queue.Queue()
            with clients_lock:
                clients.append(q)
            with ser_lock:
                q.put(f"#connected {ser.port}" if ser else "#disconnected")
            try:
                while True:
                    try:
                        line = q.get(timeout=15)
                        self.wfile.write(f"data: {line}\n\n".encode())
                    except queue.Empty:
                        self.wfile.write(b": keep-alive\n\n")
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                pass
            finally:
                with clients_lock:
                    clients.remove(q)
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/cmd":
            self.send_error(404)
            return
        cmd = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode(errors="replace").strip()
        ok = False
        if cmd.startswith("REC "):  # handled by the detector, not the board
            ok = cmd[4:] in (*Detector.LABELS, "undo")
            if ok:
                requests.append(cmd[4:])
        elif cmd and "\n" not in cmd and len(cmd) < 32:
            with ser_lock:
                if ser:
                    try:
                        ser.write((cmd + "\n").encode())
                        ok = True
                    except serial.SerialException:
                        pass
        self.send_response(200 if ok else 503)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(b"ok" if ok else b"board not connected")


if __name__ == "__main__":
    if not ARGS.rules and not MODEL.exists():
        print("No trained model found, training one from data/")
        train()
    threading.Thread(target=serial_loop, daemon=True).start()
    print(f"Dashboard: http://localhost:{HTTP_PORT}   (Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", HTTP_PORT), Handler).serve_forever()
