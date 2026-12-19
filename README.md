![Mecha-Fisher](docs/media/cover.png)

# Mecha-Fisher

An ice-fishing rod that detects a bite and reels in the line automatically. An Arduino reads the sensors, a Random Forest on a laptop classifies the movement, and a stepper motor pulls up the line.

![The line is tugged, the system detects it and the motor lifts the float](docs/media/demo.gif)

[Demo video](docs/media/demo.mp4) · [Hardware](docs/hardware.md) · [Machine learning](docs/machine-learning.md)

Built by a team of three in about five hours at Hardware Tinker Night (Tinker's Garage, Turku Startup Hub), December 2026. Because time was short, much of the code and documentation was developed with AI assistance.

## How it works

```mermaid
flowchart LR
  T[Tilt switch] --> A[Arduino UNO R4]
  W[Water probe] --> A
  A -- 50 Hz over USB --> M[Random Forest]
  M -- bite --> A
  A --> S[Stepper motor]
  M --> D[Web dashboard]
```

The model classifies the last 2 seconds of sensor data as **idle**, **wind**, **wave** or **bite**. Two bite predictions in a row with at least 90% certainty trigger the motor, but only if the winch is armed and the probe is in water.

![The dashboard shows an ice hole that spells out the prediction and reacts to a bite](docs/media/dashboard.gif)

*Dashboard in demo mode.*

## Results

| Clips collected on the rig | Classified as a bite |
|---|---|
| Tugs on the line | 11 of 11 |
| Still rod | 0 of 20 |
| Slow rocking | 0 of 5 |

Tugs and still rod are cross-validated; rocking was never used for training. The training data also includes simulated wind and wave clips.

**Limitations:** tugs were made by hand, not by fish. The tilt switch missed 9 of 20 recorded tugs, which are not counted above. The wind and wave classes were added after the event and have not been tested on the rig.

## Getting started

Try the dashboard without hardware: open `laptop/sensor_dashboard.html` and press **Demo data**.

With the rig, using [arduino-cli](https://arduino.github.io/arduino-cli/) and [uv](https://docs.astral.sh/uv/):

```bash
# firmware
arduino-cli core install arduino:renesas_uno
arduino-cli lib install AccelStepper
arduino-cli compile -b arduino:renesas_uno:minima firmware/ice_winch
arduino-cli upload -b arduino:renesas_uno:minima -p /dev/ttyACM0 firmware/ice_winch

# dashboard and model, then open http://localhost:8000
uv venv --python 3.12
uv pip install -r laptop/requirements.txt
.venv/bin/python laptop/bridge.py
```

## Project structure

| Folder | Contents |
|---|---|
| `firmware/` | Arduino sketch |
| `laptop/` | USB bridge, dashboard, training and simulation |
| `model/` | Trained model and test results |
| `data/` | Local recordings, not published |
| `tests/` | End-to-end test with a simulated board |
| `docs/` | Documentation and media |

## The build

| ![First prototype](docs/media/first-prototype.jpg) | ![Float with the water probe](docs/media/float.jpg) | ![Arduino, driver and motor](docs/media/build.jpg) |
|:---:|:---:|:---:|
| First prototype | Float with the water probe | Arduino, driver and motor |

## Team

[@Sairanyx](https://github.com/Sairanyx) · [@ThorbenJS](https://github.com/ThorbenJS) · [@yasashagit](https://github.com/yasashagit)
