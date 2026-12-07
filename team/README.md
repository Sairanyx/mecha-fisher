# Team plan: who does what

We split the project into **3 parts**. Each person follows their own step-by-step guide:

| Part | Person | Guide | In one sentence |
|---|---|---|---|
| **1. Electronics** | Person 1 | [1-electronics.md](1-electronics.md) | Wire every sensor, the LED and the motor to the Arduino on the breadboard. |
| **2. Code** | Person 2 | [2-code.md](2-code.md) | Upload the code, test each part as it's wired, tune the numbers, then do the AI upgrade. |
| **3. Build & demo** | Person 3 | [3-build-and-demo.md](3-build-and-demo.md) | Build the fishing rig from recycled stuff, then prepare and run the demo. |

You don't need to read the big README. Just follow your own guide.
The big README is the reference if something is unclear.

## What we're building (30-second version)

A small fishing rod over a bowl of water. A motor moves the line up and down (jigging) to attract fish.
A **tilt sensor** on the rod tip feels the fish pull. A **water sensor** makes sure the line is in the water.
A **knob** controls everything. When a fish bites, the motor releases a latch, a rubber band snaps
the rod up (the hook-set), and the **LED** flashes.

![The rig, side view](img/rig-side.svg)

### How the parts talk to each other

```mermaid
flowchart LR
    K["Knob<br/>turn = depth / speed<br/>press = start / stop"] --> A
    T["Tilt sensor<br/>on the rod tip"] --> A
    W["Water sensor<br/>in the bowl"] --> A
    A(("Arduino<br/>UNO R4")) --> M["Motor<br/>jigging + hook-set"]
    A --> L["LED<br/>status / bite"]
    A -.-> P["Laptop<br/>status messages"]
```

### What happens when a fish bites

![Armed vs hook-set](img/hookset.svg)

### The 2 hours at a glance

```mermaid
gantt
    title 2-hour build sprint
    dateFormat HH:mm
    axisFormat %H:%M
    section 1 Electronics
    Rails, tilt, water, knob, LED     :p1a, 00:00, 25m
    Motor + external power            :p1b, after p1a, 20m
    Mount the sensors on the rig      :p1c, after p1b, 20m
    section 2 Code
    Install + first upload            :p2a, 00:00, 15m
    Test each part as it's wired      :p2b, after p2a, 30m
    Tune the numbers                  :p2c, after p2b, 20m
    AI upgrade (optional)             :p2d, after p2c, 35m
    section 3 Build & demo
    Collect materials                 :p3a, 00:00, 10m
    Base, rod, spring, latch          :p3b, after p3a, 30m
    Spool, arm, tip, water sensor     :p3c, after p3b, 25m
    Fix mechanics / help with AI      :p3d, after p3c, 35m
    section Everyone
    Rehearse the demo                 :r1, 01:40, 20m
```

## Checkpoints (everyone meets at the Arduino)

| Time | Checkpoint | Done when |
|---|---|---|
| **0:25** | Sensors wired | Person 2 sees the water, tilt and knob values change on the laptop |
| **0:45** | Motor alive | The knob moves the motor, and pressing it starts jigging |
| **1:05** | Rig complete | Full test in the bowl: jigging, a tug gives a bite, the latch trips. **Decide whether to do the AI part** |
| **1:40** | Feature freeze | Nothing new. Only fixes. Save the working code |
| **1:50** | Rehearsal | Run the demo twice |

## Golden rules
1. **Test one thing at a time.** Never wire everything and then test.
2. **Unplug the USB before you change wires.**
3. **Keep the Arduino and laptop away from the water** (at least 30 cm).
4. If you're stuck for more than 10 minutes, say so out loud and someone helps.
