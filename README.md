![Mecha-Fisher](docs/media/cover.png)

# <img src="docs/img/logo.svg" alt="" width="40" align="top"> Mecha-Fisher

**An ice-fishing rod that feels the bite and reels in by itself.**

[![License: all rights reserved](https://img.shields.io/badge/license-all_rights_reserved-8fdcf2?labelColor=0b1e2a)](LICENSE)
![Built at Hardware Tinker Night, Turku](https://img.shields.io/badge/built_at-Hardware_Tinker_Night%2C_Turku-8fdcf2?labelColor=0b1e2a)
[![Arduino UNO R4](https://img.shields.io/badge/Arduino-UNO_R4-8fdcf2?labelColor=0b1e2a&logo=arduino&logoColor=8fdcf2)](docs/hardware.md)
[![Model: Random Forest](https://img.shields.io/badge/model-Random_Forest-8fdcf2?labelColor=0b1e2a&logo=scikitlearn&logoColor=8fdcf2)](docs/machine-learning.md)

Two small sensors watch the line. A machine learning model on a laptop decides if the movement is wind, waves or a fish. If it is a bite, a motor pulls up the line.

![The line is tugged, the system detects it and the motor lifts the float](docs/media/demo.gif)

[Demo video](docs/media/demo.mp4) · [Hardware](docs/hardware.md) · [Machine learning](docs/machine-learning.md)

A team of three built this demo in about five hours at Hardware Tinker Night (Tinker's Garage, Turku Startup Hub) in December 2026. Because time was short, much of the code and documentation was developed with AI assistance.

## The idea

For some communities, ice fishing is food and income, not a hobby. With the line deep under the ice, it is hard to know if there is a fish on it, and a missed bite is a lost catch. We wanted to help the people who depend on every catch, with a rod that notices the bite and reels in for them.

## What we made

- **A working rig.** A rod tip with a tilt switch, a foam float with a water probe, and a spool turned by a stepper motor.
- **A bite detector.** A Random Forest that tells idle, wind, wave and bite apart.
- **A live dashboard.** It shows every sensor, the bite chance and the line, and it controls the winch.

## The dashboard

![The dashboard in demo mode, with an ice hole that spells out the prediction and live graphs that react to a bite](docs/media/dashboard.gif)

| Graph | What it shows |
|---|---|
| Water level | If the probe is in the water, and how much the surface moves |
| Rod tip movement | How often the tilt switch flips each second |
| Line reeled in | How far the motor has pulled the line |
| Bite chance | How sure the model is, and the level where it reels in |

The recording shows demo data. To try it yourself without any hardware, open `laptop/sensor_dashboard.html` in a browser, press **Demo data** and then **Arm**.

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

The model looks at the last 2 seconds of sensor data. It reels in after two bite predictions in a row with at least 90% certainty, and only if the winch is armed and the probe is in water.

## Results

| Clips collected on the rig | Classified as a bite |
|---|---|
| Tugs on the line | 11 of 11 |
| Still rod | 0 of 20 |
| Slow rocking | 0 of 5 |

Tugs and still rod are cross-validated. Rocking was never used for training. The training data also includes simulated wind and wave clips.

**Limitations:** tugs were made by hand, not by fish. The tilt switch missed 9 of 20 recorded tugs, which are not counted above. The wind and wave classes were added after the event and have not been tested on the rig.

## Who could use this in the future

This is a small demo, not a product. With more work, the same idea could help:

- **Communities and fishers who live from the catch**, so fewer bites go unnoticed.
- **Ice fishers** who want to wait somewhere warm or watch several holes at once.
- **People with limited hand strength or mobility**, for whom holding a rod or reeling in is hard.
- **Schools and hobbyists** who want a small, complete example of sensors, machine learning and a motor working together.
- **Researchers and fishing clubs** who want to log when and how often fish bite.
- **Other line and pull alarms**, such as nets, mooring lines or fences.

The next steps would be tests with real fish on real ice, a more sensitive tip sensor, and running the model on the Arduino so no laptop is needed. Fishing rules differ between places, so check if automatic or unattended rods are allowed.

## Getting started

You need the rig, [arduino-cli](https://arduino.github.io/arduino-cli/) and [uv](https://docs.astral.sh/uv/):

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
| `data/` | Simulated wind and wave clips. Our own recordings are not published |
| `tests/` | End-to-end test with a simulated board |
| `docs/` | Documentation and media |

## The build

| ![First prototype](docs/media/first-prototype.jpg) | ![Float with the water probe](docs/media/float.jpg) | ![Arduino, driver and motor](docs/media/build.jpg) |
|:---:|:---:|:---:|
| First prototype | Float with the water probe | Arduino, driver and motor |

## Team

[@Sairanyx](https://github.com/Sairanyx) · [@ThorbenJS](https://github.com/ThorbenJS) · [@yasashagit](https://github.com/yasashagit)

## License

© 2026 the Mecha-Fisher team. All rights reserved. You are welcome to look around, but please ask us before using or copying anything. See [LICENSE](LICENSE).

---

Part of my portfolio. More projects and my studies: [journey-to-ai-robotics](https://github.com/Sairanyx/journey-to-ai-robotics)
