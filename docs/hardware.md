# Hardware

## Parts

| Part | Job |
|---|---|
| Arduino UNO R4 Minima | Reads the sensors, drives the motor, talks to the laptop over USB |
| Waveshare Tilt Sensor | On the rod tip. Gives 0 or 1, not an angle |
| Waveshare Liquid Level Sensor | In the foam float. Gives 0 to 1023 |
| 28BYJ-48 stepper motor with ULN2003 driver (Whadda WPI401) | Turns the spool |
| Fishing rod, spool, foam, cardboard box, bowl of water | Everything else |
| Optional: rotation sensor with button, LED with a 1 kΩ resistor | Control and status without the laptop |

## Wiring

![Wiring diagram](img/wiring.svg)

| Module | Pin | Arduino |
|---|---|---|
| Tilt sensor | DOUT | D5 |
| | VCC / GND | 5V / GND |
| Water probe | AOUT | A0 |
| | VCC | **D7** |
| | GND | GND |
| ULN2003 | IN1, IN2, IN3, IN4 | D8, D9, D10, D11 |
| | + / − | 5 V supply / its −, joined to Arduino GND |
| Rotation sensor (optional) | CLK, DT, SW | D2, D3, D4 |
| LED (optional) | long leg, through 1 kΩ | D6 |

- **The probe is powered from D7, not 5V.** It is switched on for 10 ms about four times a second, which slows corrosion.
- **The R4 allows only about 8 mA per pin,** so use 470 Ω or more for the LED.
- **A separate 5 V supply for the motor is recommended.** Its minus must be joined to the Arduino's GND.

Keep the Arduino and the laptop away from the water. Only the probe's sensing area may get wet.

## States

| State | Meaning | Leaves when |
|---|---|---|
| `STANDBY` | Motor off | **Arm** is pressed and the probe is wet |
| `ARMED` | Waiting for a bite | Bite, **Disarm**, or the probe gets dry |
| `REELING` | Pulling the line up, 1.5 turns by default | Done, or **Stop** |
| `LANDED` | Holding the line | **Reset** |

## Serial protocol

115200 baud, one line per message.

| Direction | Line | Meaning |
|---|---|---|
| Board to laptop | `S 1,0,0,465,1,0` | 50 times a second: tilt, flips, motor moving, water, wet, armed |
| | `status state=ARMED water=465(wet) ...` | Four times a second, for the dashboard |
| | `STATE ...`, `BITE (...)`, `LANDED ...`, `NO_WATER ...` | Events |
| Laptop to board | `ARM`, `DISARM`, `PULL`, `STOP`, `RESET` | Control |
| | `TURNS 1.5`, `RATE 14`, `DIR -1`, `JOG 512`, `WATER 110 60` | Settings, lost when the board restarts |
| | `AUTO 0`, `BITE` | Sent by the laptop: switch off the board's own bite rule, and reel in if armed |

Without the model (`bridge.py --rules`) the board decides by itself: 4 flips within a second, or a pull held for 1.2 s.

## Common problems

| Problem | Fix |
|---|---|
| Upload fails with `LIBUSB_ERROR_ACCESS` (Linux) | Add the rule below, then unplug and replug the board |
| `Permission denied` on `/dev/ttyACM0` | Add yourself to the group that owns the port (`uucp` on Arch, `dialout` on Debian and Ubuntu), then log out and in |
| Port busy | Close the Serial Monitor. Only one program can use the port |
| Arm does nothing | The probe is dry, or its thresholds don't fit. Change them in the settings on the dashboard |
| Tilt never changes | Turn the sensor until a small tug flips it. A loose D5 wire also reads a constant 1 |
| Tugs show in the chart but nothing reels in | Press **Reset**, then **Arm** |
| Motor buzzes without turning | Lower the reel speed, then check the order of IN1 to IN4 |

```bash
echo 'SUBSYSTEMS=="usb", ATTRS{idVendor}=="2341", MODE:="0666"' | sudo tee /etc/udev/rules.d/60-arduino-renesas.rules
sudo udevadm control --reload-rules
```
