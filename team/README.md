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
