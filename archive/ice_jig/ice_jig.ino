/*
  Ice-Fishing Jig & Bite Detector  (Arduino UNO R4 Minima)
  ---------------------------------------------------------
  Stage 1: non-blocking state machine + rule-based bite detection
  Stage 2: set OUTPUT_MODE 1 to stream data to Edge Impulse,
           then define USE_EI and include your exported library.

  WIRING (see README.md for the full table)
    Encoder CLK/SIA -> D2 (interrupt)   Encoder DT/SIB -> D3 (interrupt)
    Encoder SW      -> D4               Tilt DOUT      -> D5
    LED (+1k resistor) -> D6            Liquid VCC     -> D7 (switched power)
    Liquid AOUT     -> A0               ULN2003 IN1..IN4 -> D8..D11
    All sensor VCC -> 5V, all GND -> GND, motor driver on EXTERNAL 5V,
    external supply GND tied to Arduino GND.

  CONTROLS
    Turn knob in STANDBY      -> MANUAL_DEPTH: moves the line up/down
    Turn knob in AUTO_JIG     -> jig speed 1..10
    Short press               -> STANDBY/MANUAL <-> AUTO_JIG (needs water)
    Long press (1.5 s)        -> reset to STANDBY (re-arm after a bite)

  Library: AccelStepper (arduino-cli lib install AccelStepper)
*/

#include <AccelStepper.h>

// ---------- build options ----------
#define OUTPUT_MODE 0   // 0 = human-readable events, 1 = Edge Impulse data forwarder (CSV @ 50 Hz)
// #define USE_EI       // Stage 2: uncomment after installing your Edge Impulse Arduino library

#ifdef USE_EI
#include <ice_jig_inferencing.h>   // rename to <YOUR_PROJECT_inferencing.h>
#endif

// ---------- pins ----------
const uint8_t PIN_ENC_A = 2, PIN_ENC_B = 3, PIN_ENC_SW = 4;
const uint8_t PIN_TILT = 5, PIN_ALERT_LED = 6, PIN_WATER_PWR = 7, PIN_WATER = A0;
// 28BYJ-48 needs coil order IN1, IN3, IN2, IN4
AccelStepper motor(AccelStepper::HALF4WIRE, 8, 10, 9, 11);

// ---------- tuning (change these at the table) ----------
const long  STEPS_PER_REV   = 4096;  // half-steps per output-shaft turn
int         WATER_ON        = 300;   // analog value meaning "probe is wet" (calibrate!)
int         WATER_OFF       = 220;   // hysteresis: below this = dry
const long  JIG_STEPS       = 4096;  // how far one jig lifts: 4096 = one full turn (360 deg) of the spool
const long  HOOKSET_STEPS   = -1024; // rotate BACKWARD 90 deg past home to trip the latch
const long  MANUAL_PER_CLICK= 128;   // line moved per encoder detent in manual mode
const int   ENC_DIV         = 4;     // encoder transitions per detent (try 2 if it feels slow)
const unsigned long LONG_PRESS_MS = 1500;
const unsigned long BLANK_MS      = 150;  // ignore tilt this long after the motor stops
const int           TAP_EDGES     = 4;     // 4 tilt flips (= two separate tugs) ...
const unsigned long TAP_WINDOW_MS = 1000;  // ... within this window = bite. One wobble (2 flips) = wave, ignored
const unsigned long HOLD_MS       = 1200;  // tip held off its rest state this long = bite (a wave lets go sooner)
const unsigned long MAX_EXTEND_MS = 1500;  // a pause waits at most this much longer for a possible bite to finish

// ---------- state ----------
enum State { STANDBY, MANUAL_DEPTH, AUTO_JIG, BITE_TRIGGERED };
enum JigPhase { J_IDLE, J_LIFT, J_PAUSE_TOP, J_DROP, J_REST };
const char* STATE_NAME[] = {"STANDBY", "MANUAL_DEPTH", "AUTO_JIG", "BITE_TRIGGERED"};

State state = STANDBY;
JigPhase phase = J_IDLE;
int jigSpeed = 5;                 // 1..10, set by knob in AUTO_JIG
int turnRate = 1000;              // max motor speed in half-steps/s (100..1500; 1000 ~ 14.6 RPM), set from the laptop.
                                  // a 28BYJ-48 on 5 V may stall above ~1000: lower it if the motor buzzes
unsigned long phaseStart = 0, motorStoppedAt = 0;
bool motorEnabled = false;      // coils powered?

// encoder (updated in interrupts)
volatile long encRaw = 0;
volatile uint8_t encPrev = 0;
long encLast = 0;

// button
bool btnDown = false, longFired = false;
unsigned long btnSince = 0;

// water sensor (powered only while reading, to slow corrosion)
int waterLevel = 0;
bool waterOk = false;
unsigned long waterT = 0;
bool waterPowered = false;

// tilt
int tiltState = 0, tiltRaw = 0, tiltRest = 0;
unsigned long tiltChangedAt = 0, tiltOffRestSince = 0, tapFirstAt = 0;
int tapCount = 0;                 // flips counted in the current quiet window
int tiltEdges = 0;                // edges counted since last 50 Hz sample (for ML)
bool restCaptured = false;

// output timing
unsigned long sampleT = 0, statusT = 0, ledT = 0;

// ---------- helpers ----------
unsigned long motorQuietFor(unsigned long now);
void triggerBite(const char* why);
void fireBite(const char* why);
void say(const char* msg) {
#if OUTPUT_MODE == 0
  Serial.println(msg);
#endif
}

void setState(State s) {
  state = s;
  phase = J_IDLE;
  tapCount = 0; tiltOffRestSince = 0; restCaptured = false;   // no leftover bite state from before
#if OUTPUT_MODE == 0
  Serial.print("STATE "); Serial.println(STATE_NAME[s]);
#endif
}

void encISR() {
  // quadrature state table: +1 / -1 for valid transitions, 0 for bounce
  static const int8_t table[16] = {0,-1,1,0, 1,0,0,-1, -1,0,0,1, 0,1,-1,0};
  uint8_t cur = (digitalRead(PIN_ENC_A) << 1) | digitalRead(PIN_ENC_B);
  encRaw += table[(encPrev << 2) | cur];
  encPrev = cur;
}

long readDetents() {
  noInterrupts(); long r = encRaw; interrupts();
  long det = r / ENC_DIV;
  long delta = det - encLast;
  encLast = det;
  return delta;
}

float jigMaxSpeed() { return turnRate * (0.3f + 0.07f * jigSpeed); }  // speed 1 = 37% .. speed 10 = 100% of the turn rate

void motorTo(long target, float speed, float accel, bool capped = true) {
  motor.enableOutputs(); motorEnabled = true;
  motor.setMaxSpeed(capped ? min(speed, (float)turnRate) : speed);   // turn rate limits every move but the hook-set
  motor.setAcceleration(accel);
  motor.moveTo(target);
}

// ---------- water: power on, wait 10 ms, read, power off, every 250 ms ----------
void updateWater(unsigned long now) {
  if (!waterPowered && now - waterT >= 250) {
    digitalWrite(PIN_WATER_PWR, HIGH); waterPowered = true; waterT = now;
  } else if (waterPowered && now - waterT >= 10) {
    waterLevel = analogRead(PIN_WATER);
    digitalWrite(PIN_WATER_PWR, LOW); waterPowered = false; waterT = now;
    if (!waterOk && waterLevel > WATER_ON) waterOk = true;
    if (waterOk && waterLevel < WATER_OFF) waterOk = false;
  }
}

// ---------- actions (used by the button and by laptop commands) ----------
void startJig() {                    // short press from STANDBY / MANUAL_DEPTH
  if (state != STANDBY && state != MANUAL_DEPTH) return;
  if (!waterOk) { say("NO_WATER: lower the probe into the water first"); return; }
  // the chosen depth becomes home (0), even if the motor is still on its way there;
  // from STANDBY the motor already is at home or heading to it, so home stays put
  if (state == MANUAL_DEPTH) motor.setCurrentPosition(motor.currentPosition() - motor.targetPosition());
  setState(AUTO_JIG);
}
void stopJig() {                     // short press during AUTO_JIG
  if (state != AUTO_JIG) return;
  motorTo(0, 2000, 3000);
  setState(STANDBY);
}
void resetRig() {                    // long press, from anywhere
  motorTo(0, 2000, 3000);              // return to home so the latch can be re-cocked
  setState(STANDBY);
}
void setSpeed(int s) {
  jigSpeed = constrain(s, 1, 10);
#if OUTPUT_MODE == 0
  Serial.print("SPEED "); Serial.println(jigSpeed);
#endif
}
void jog(long steps) {               // same as turning the knob in STANDBY / MANUAL_DEPTH
  if (state != STANDBY && state != MANUAL_DEPTH) { say("ERR jog only works when not jigging"); return; }
  if (state == STANDBY) setState(MANUAL_DEPTH);
  motorTo(motor.targetPosition() + steps, 2000, 3000);
}

// ---------- button: short vs long press ----------
void updateButton(unsigned long now) {
  bool down = digitalRead(PIN_ENC_SW) == LOW;
  if (down && !btnDown) { btnDown = true; btnSince = now; longFired = false; }
  if (down && btnDown && !longFired && now - btnSince > LONG_PRESS_MS) {
    longFired = true;
    resetRig();
  }
  if (!down && btnDown) {
    btnDown = false;
    if (!longFired && now - btnSince > 30) {        // 30 ms debounce
      if (state == AUTO_JIG) stopJig(); else startJig();
    }
  }
}

// ---------- laptop commands (one per line, from the dashboard or the Serial Monitor) ----------
//   START  STOP  RESET  SPEED <1-10>  RATE <100-1000 half-steps/s>  JOG <half-steps>  WATER <on> <off>
void handleCommand(char* c) {
  long a = 0, b = 0;
  if      (!strcmp(c, "START")) startJig();
  else if (!strcmp(c, "STOP"))  stopJig();
  else if (!strcmp(c, "RESET")) resetRig();
  else if (sscanf(c, "SPEED %ld", &a) == 1) setSpeed((int)a);
  else if (sscanf(c, "RATE %ld", &a) == 1) {
    turnRate = constrain(a, 100L, 1500L);
    if (motor.distanceToGo() != 0 && state != BITE_TRIGGERED) motor.setMaxSpeed(min(motor.maxSpeed(), (float)turnRate));
#if OUTPUT_MODE == 0
    Serial.print("RATE "); Serial.println(turnRate);
#endif
  }
  else if (sscanf(c, "JOG %ld", &a) == 1)   jog(constrain(a, -4096L, 4096L));
  else if (sscanf(c, "WATER %ld %ld", &a, &b) == 2 && a > b && b >= 0 && a <= 1023) {
    WATER_ON = a; WATER_OFF = b;
#if OUTPUT_MODE == 0
    Serial.print("WATER thresholds on="); Serial.print(WATER_ON); Serial.print(" off="); Serial.println(WATER_OFF);
#endif
  }
  else say("ERR unknown command (try START, STOP, RESET, SPEED 5, RATE 500, JOG 128, WATER 300 220)");
}
void updateSerial() {
  static char line[32]; static uint8_t n = 0;
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\r') continue;
    if (ch == '\n') { line[n] = 0; if (n) handleCommand(line); n = 0; }
    else if (n < sizeof(line) - 1) line[n++] = toupper(ch);
  }
}

// ---------- tilt: debounce + edge counting ----------
void updateTilt(unsigned long now) {
  int r = digitalRead(PIN_TILT);
  if (r != tiltRaw) { tiltRaw = r; tiltChangedAt = now; }
  if (now - tiltChangedAt > 5 && tiltRaw != tiltState) {   // 5 ms debounce
    tiltState = tiltRaw;
    tiltEdges++;
    if (state == AUTO_JIG && motorQuietFor(now) >= BLANK_MS) {
      if (tapCount == 0 || now - tapFirstAt > TAP_WINDOW_MS) { tapCount = 0; tapFirstAt = now; }
      if (++tapCount >= TAP_EDGES) triggerBite("double tap");
    }
  }
}

unsigned long motorQuietFor(unsigned long now) {  // ms since the motor stopped (0 while moving)
  if (motor.distanceToGo() != 0) return 0;
  return now - motorStoppedAt;
}

void triggerBite(const char* why) {
#ifdef USE_EI
  (void)why;  // with the model enabled, rules only log; the model decides (see runModel)
  return;
#endif
  fireBite(why);
}

void fireBite(const char* why) {
  if (state != AUTO_JIG) return;
#if OUTPUT_MODE == 0
  Serial.print("BITE ("); Serial.print(why); Serial.println(")");
#endif
  setState(BITE_TRIGGERED);
  motorTo(HOOKSET_STEPS, 1200, 5000, false);  // fast backward swing trips the latch
}

// ---------- auto jig: lift, pause, drop, rest ----------
void updateJig(unsigned long now) {
  bool moving = motor.distanceToGo() != 0;
  if (moving) tapCount = 0;            // flips from different quiet windows never add up
  unsigned long pauseMs = 1200 - jigSpeed * 80;     // 1120..400 ms
  // a pause never ends in the middle of a possible bite, so short pauses at high speed still catch it
  // (capped, so steady rocking from waves can't hold the jig still forever)
  bool biteInProgress = tiltOffRestSince != 0 || (tapCount > 0 && now - tapFirstAt <= TAP_WINDOW_MS);
  unsigned long pauseLen = (phase == J_REST) ? pauseMs * 2 : pauseMs;
  bool pauseOver = now - phaseStart > pauseLen && (!biteInProgress || now - phaseStart > pauseLen + MAX_EXTEND_MS);
  switch (phase) {
    case J_IDLE:  motorTo(JIG_STEPS, jigMaxSpeed(), 3000); phase = J_LIFT; break;        // lift
    case J_LIFT:  if (!moving) { phase = J_PAUSE_TOP; phaseStart = now; restCaptured = false; } break;
    case J_PAUSE_TOP:
      if (pauseOver) { motorTo(0, jigMaxSpeed(), 3000); phase = J_DROP; }      // fast drop
      break;
    case J_DROP:  if (!moving) { phase = J_REST; phaseStart = now; restCaptured = false; } break;
    case J_REST:
      if (pauseOver) { phase = J_IDLE; }
      break;
  }

  // "held" bite: rod tip stays off its rest position while the motor is still
  if ((phase == J_PAUSE_TOP || phase == J_REST) && motorQuietFor(now) >= BLANK_MS) {
    if (!restCaptured) { tiltRest = tiltState; restCaptured = true; tiltOffRestSince = 0; }
    if (tiltState != tiltRest) {
      if (!tiltOffRestSince) tiltOffRestSince = now;
      else if (now - tiltOffRestSince > HOLD_MS) triggerBite("held pull");
    } else tiltOffRestSince = 0;
  }

  if (!waterOk) {                     // safety interlock: probe out of water
    say("NO_WATER: auto-jig stopped");
    motorTo(0, 2000, 3000);
    setState(STANDBY);
  }
}

// ---------- LED patterns ----------
void updateLed(unsigned long now) {
  bool on = false;
  switch (state) {
    case STANDBY:        on = (now / 1000) % 10 == 0; break;          // short blip every 10 s
    case MANUAL_DEPTH:   on = (now / 500) % 2; break;                  // slow blink
    case AUTO_JIG:       on = (phase == J_LIFT || phase == J_DROP); break;
    case BITE_TRIGGERED: on = (now / 100) % 2; break;                  // fast flash
  }
  digitalWrite(PIN_ALERT_LED, on);
}

#ifdef USE_EI
// ---------- Stage 2: Edge Impulse classifier on a sliding window ----------
// Feature order MUST match the data forwarder columns: tilt, edges, phase, water
static float eiBuf[EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE];
static size_t eiIdx = 0;
static bool eiFull = false;
unsigned long eiT = 0;

void eiPush(float a, float b, float c, float d) {
  float f[4] = {a, b, c, d};
  for (int i = 0; i < 4; i++) {
    eiBuf[eiIdx++] = f[i];
    if (eiIdx >= EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE) { eiIdx = 0; eiFull = true; }
  }
}

void runModel(unsigned long now) {
  if (!eiFull || now - eiT < 250 || state != AUTO_JIG) return;   // classify 4x per second
  eiT = now;
  static float win[EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE];
  for (size_t i = 0; i < EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE; i++)    // unroll ring buffer, oldest first
    win[i] = eiBuf[(eiIdx + i) % EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE];
  signal_t sig;
  numpy::signal_from_buffer(win, EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE, &sig);
  ei_impulse_result_t res = {0};
  if (run_classifier(&sig, &res, false) != EI_IMPULSE_OK) return;
  for (size_t i = 0; i < EI_CLASSIFIER_LABEL_COUNT; i++) {
    if (strcmp(res.classification[i].label, "FISH_BITE") == 0 && res.classification[i].value > 0.80f) {
      fireBite("model");
    }
  }
}
#endif

// ---------- setup / loop ----------
void setup() {
  Serial.begin(115200);
  pinMode(PIN_ENC_A, INPUT_PULLUP);
  pinMode(PIN_ENC_B, INPUT_PULLUP);
  pinMode(PIN_ENC_SW, INPUT_PULLUP);
  pinMode(PIN_TILT, INPUT_PULLUP);
  pinMode(PIN_ALERT_LED, OUTPUT);
  pinMode(PIN_WATER_PWR, OUTPUT);
  encPrev = (digitalRead(PIN_ENC_A) << 1) | digitalRead(PIN_ENC_B);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_A), encISR, CHANGE);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_B), encISR, CHANGE);
  tiltState = tiltRaw = digitalRead(PIN_TILT);
  motor.setCurrentPosition(0);
  motor.disableOutputs();
  sampleT = millis();
  say("READY: STANDBY. Turn knob = set depth, press = auto-jig, hold = reset");
}

void loop() {
  unsigned long now = millis();
  bool wasMoving = motor.distanceToGo() != 0;
  motor.run();                                       // non-blocking: one step at most per call
  if (wasMoving && motor.distanceToGo() == 0) motorStoppedAt = now;
  // outside AUTO_JIG, power the coils off once the motor is still, even if it never had to move
  // (cool motor, save battery; the gearbox holds position)
  if (motorEnabled && state != AUTO_JIG && motor.distanceToGo() == 0) { motor.disableOutputs(); motorEnabled = false; }

  updateWater(now);
  updateButton(now);
  updateSerial();
  updateTilt(now);

  long turn = readDetents();
  if (turn) {
    if (state == STANDBY || state == MANUAL_DEPTH) {
      if (state == STANDBY) setState(MANUAL_DEPTH);
      motorTo(motor.targetPosition() + turn * MANUAL_PER_CLICK, 2000, 3000);
    } else if (state == AUTO_JIG) {
      setSpeed(jigSpeed + (int)turn);
    }
  }

  if (state == AUTO_JIG) updateJig(now);
  updateLed(now);

  // 50 Hz sample: Edge Impulse CSV and/or model buffer
  if (now - sampleT >= 20) {
    sampleT += 20;
#if OUTPUT_MODE == 1
    Serial.print(tiltState); Serial.print(',');
    Serial.print(tiltEdges); Serial.print(',');
    Serial.print(state == AUTO_JIG ? (int)phase : 0); Serial.print(',');
    Serial.println(waterLevel);
#endif
#ifdef USE_EI
    eiPush(tiltState, tiltEdges, state == AUTO_JIG ? (int)phase : 0, waterLevel);
#endif
    tiltEdges = 0;
  }
#ifdef USE_EI
  runModel(now);
#endif

#if OUTPUT_MODE == 0
  if (now - statusT >= 1000) {        // 1 Hz status for the Serial Monitor
    statusT = now;
    Serial.print("status state="); Serial.print(STATE_NAME[state]);
    Serial.print(" water="); Serial.print(waterLevel); Serial.print(waterOk ? "(wet)" : "(dry)");
    Serial.print(" tilt="); Serial.print(tiltState);
    Serial.print(" speed="); Serial.print(jigSpeed);
    Serial.print(" pos="); Serial.print(motor.currentPosition());
    Serial.print(" won="); Serial.print(WATER_ON); Serial.print(" woff="); Serial.print(WATER_OFF);
    Serial.print(" rate="); Serial.println(turnRate);
  }
#endif
}
