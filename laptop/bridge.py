#!/usr/bin/env python3
"""USB bridge for the dashboard: holds the Arduino's serial port and serves the page.

  uv run --with pyserial laptop/bridge.py            # auto-detect /dev/ttyACM*
  uv run --with pyserial laptop/bridge.py /dev/ttyACM1
Then open http://localhost:8000 in any browser.

Close the Serial Monitor first (only one program can use the port).
It reconnects by itself after a code upload or a replug.

  GET  /        the dashboard
  GET  /events  every line the board prints, as Server-Sent Events
  POST /cmd     one command line for the board (START, STOP, SPEED 5, ...)
"""
import glob, pathlib, queue, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import serial

HERE = pathlib.Path(__file__).resolve().parent
PAGE = HERE / "sensor_dashboard.html"
PORT_ARG = next((a for a in sys.argv[1:] if not a.startswith("-")), None)
HTTP_PORT = 8000

clients: list[queue.Queue] = []
clients_lock = threading.Lock()
ser = None
ser_lock = threading.Lock()


def broadcast(line: str):
    with clients_lock:
        for q in clients:
            q.put(line)


def find_port():
    if PORT_ARG:
        return PORT_ARG
    ports = sorted(glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*"))
    return ports[0] if ports else None


def serial_loop():
    """Keep the board connected; forward every line to the browser."""
    global ser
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
                buf += s.read(256)
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    broadcast(line.decode(errors="replace").strip())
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
        if cmd and "\n" not in cmd and len(cmd) < 32:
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
    threading.Thread(target=serial_loop, daemon=True).start()
    print(f"Dashboard: http://localhost:{HTTP_PORT}   (Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", HTTP_PORT), Handler).serve_forever()
