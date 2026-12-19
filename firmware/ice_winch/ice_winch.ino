/*
  Mecha-Fisher winch  (Arduino UNO R4 Minima)
  ------------------------------------------
  Streams the tilt and water sensors to the laptop and reels the line in on a bite.
  The laptop's model decides what is a bite (AUTO 0), or the rule on this board (AUTO 1).

  STANDBY  --arm (water OK)-->  ARMED  --bite-->  REELING  --done-->  LANDED  --reset-->  STANDBY

  WIRING
    Encoder CLK/SIA -> D2   DT/SIB -> D3   SW -> D4 (or a wire you tap to GND)
    Tilt DOUT -> D5         LED (+1k) -> D6
    Water VCC -> D7, AOUT -> A0
    ULN2003 IN1..IN4 -> D8..D11, motor power + / -, minus also to Arduino GND

  BUTTON (D4)
    short press: STANDBY -> ARMED, ARMED -> STANDBY, REELING -> stop, LANDED -> STANDBY
    long press (1.5 s): stop everything, back to STANDBY
  KNOB (in STANDBY): turn to let line out / take it in

  LAPTOP COMMANDS (115200 baud, one per line; the dashboard sends these)
    ARM  DISARM  PULL (reel now)  STOP  RESET
    RATE <2-25>       spool speed in RPM (a 28BYJ-48 on 5 V manages ~15)
    TURNS <0.25-50>   spool turns per reel-in
    DIR <1|-1>        which way is "reel in"
    JOG <steps>       move the line by hand (STANDBY only; 2048 = one turn)
    WATER <on> <off>  wet / dry thresholds for the probe
    AUTO <1|0>        1 = the board's own bite rule, 0 = the laptop's trained model decides
    BITE              sent by the model: reel in, only if ARMED

  SAMPLES (50 per second, for the model):  S tilt,flips,moving,water,wet,armed

  Library: AccelStepper
*/

#include <AccelStepper.h>

// ---------- pins ----------
const uint8_t PIN_ENC_A = 2, PIN_ENC_B = 3, PIN_ENC_SW = 4;
const uint8_t PIN_TILT = 5, PIN_ALERT_LED = 6, PIN_WATER_PWR = 7, PIN_WATER = A0;
// FULL4WIRE drives two coils at a time: more torque at speed than half-stepping
AccelStepper motor(AccelStepper::FULL4WIRE, 8, 10, 9, 11);   // 28BYJ-48 coil order IN1, IN3, IN2, IN4

// ---------- settings (the laptop can change the ones marked *) ----------
const long STEPS_PER_TURN = 2048;   // full steps per spool turn
int   reelRpm    = 14;    // * spool speed in RPM. A 28BYJ-48 on 5 V tops out around 15: if it buzzes and stops, lower it
float reelTurns  = 1.5;   // * spool turns per reel-in (bottle cap ~ 9 cm of rope per turn)
int   reelDir    = 1;     // * +1 or -1: flip if the motor lets line out instead of taking it in
int   WATER_ON   = 110;   // * probe reading above this = wet
int   WATER_OFF  = 60;    // * below this = dry
const float ACCEL = 1200;                 // steps/s^2: ramps up to full speed in ~0.4 s without losing steps
const long  JOG_PER_CLICK = 128;          // knob: line moved per click
const int   ENC_DIV = 4;
const unsigned long LONG_PRESS_MS = 1500;
const unsigned long ARM_SETTLE_MS = 500;  // ignore the tilt sensor this long after arming
const int           TAP_EDGES     = 4;    // 4 tilt flips (two tugs) ...
const unsigned long TAP_WINDOW_MS = 1000; // ... within 1 s = bite
const unsigned long HOLD_MS       = 1200; // tip held off its rest position this long = bite

// ---------- state ----------
enum State { STANDBY, ARMED, REELING, LANDED };
const char* STATE_NAME[] = {"STANDBY", "ARMED", "REELING", "LANDED"};
State state = STANDBY;
unsigned long armedAt = 0;
bool motorOn = false;

volatile long encRaw = 0; volatile uint8_t encPrev = 0; long encLast = 0;
bool btnDown = false, longFired = false; unsigned long btnSince = 0;
int waterLevel = 0; bool waterOk = false, waterPowered = false; unsigned long waterT = 0;
int tiltState = 0, tiltRaw = 0, tiltRest = 0, tapCount = 0;
unsigned long tiltChangedAt = 0, tapFirstAt = 0, offRestSince = 0;
unsigned long statusT = 0, sampleT = 0;
int flips = 0;            // tilt flips since the last sample
bool autoBite = true;     // * false = the laptop's model decides

// ---------- helpers ----------
float stepRate() { return reelRpm * STEPS_PER_TURN / 60.0f; }   // RPM -> steps/s
void setState(State s) {
  state = s;
  tapCount = 0; offRestSince = 0;
  Serial.print("STATE "); Serial.println(STATE_NAME[s]);
}

void moveTo(long target, float speed) {
  motor.enableOutputs(); motorOn = true;
  motor.setMaxSpeed(speed);
  motor.setAcceleration(ACCEL);
  motor.moveTo(target);
}

void encISR() {
  static const int8_t table[16] = {0,-1,1,0, 1,0,0,-1, -1,0,0,1, 0,1,-1,0};
  uint8_t cur = (digitalRead(PIN_ENC_A) << 1) | digitalRead(PIN_ENC_B);
  encRaw += table[(encPrev << 2) | cur];
  encPrev = cur;
}

// ---------- actions ----------
void arm() {
  if (state != STANDBY) return;
  if (!waterOk) { Serial.println("NO_WATER: lower the line and probe into the water first"); return; }
  motor.stop(); motor.setCurrentPosition(motor.currentPosition());
  armedAt = millis();
  setState(ARMED);
}
void disarm() { if (state == ARMED) setState(STANDBY); }
void reelIn(const char* why) {               // reel in the configured number of turns
  if (state != ARMED && state != STANDBY) return;
  Serial.print("BITE ("); Serial.print(why); Serial.println(")");
  moveTo(motor.currentPosition() + reelDir * lround(reelTurns * STEPS_PER_TURN), stepRate());
  setState(REELING);
}
void stopAll() {                             // stop as quickly as the motor can
  motor.setAcceleration(ACCEL * 2);
  motor.stop();
  if (state != STANDBY) setState(STANDBY);
}
void jog(long steps) {
  if (state != STANDBY) { Serial.println("ERR move the line only in STANDBY"); return; }
  moveTo(motor.targetPosition() + steps, stepRate());
}

void shortPress() {
  switch (state) {
    case STANDBY: arm(); break;
    case ARMED:   disarm(); break;
    case REELING: stopAll(); break;
    case LANDED:  setState(STANDBY); break;
  }
}

// ---------- inputs ----------
void updateWater(unsigned long now) {        // probe powered only while reading, to slow corrosion
  if (!waterPowered && now - waterT >= 250) {
    digitalWrite(PIN_WATER_PWR, HIGH); waterPowered = true; waterT = now;
  } else if (waterPowered && now - waterT >= 10) {
    waterLevel = analogRead(PIN_WATER);
    digitalWrite(PIN_WATER_PWR, LOW); waterPowered = false; waterT = now;
    if (!waterOk && waterLevel > WATER_ON) waterOk = true;
    if (waterOk && waterLevel < WATER_OFF) waterOk = false;
  }
  if (state == ARMED && !waterOk) { Serial.println("NO_WATER: disarmed"); setState(STANDBY); }
}

void updateButton(unsigned long now) {
  bool down = digitalRead(PIN_ENC_SW) == LOW;
  if (down && !btnDown) { btnDown = true; btnSince = now; longFired = false; }
  if (down && btnDown && !longFired && now - btnSince > LONG_PRESS_MS) { longFired = true; stopAll(); }
  if (!down && btnDown) { btnDown = false; if (!longFired && now - btnSince > 30) shortPress(); }
}

void updateKnob() {
  noInterrupts(); long r = encRaw; interrupts();
  long det = r / ENC_DIV, turn = det - encLast; encLast = det;
  if (turn && state == STANDBY) moveTo(motor.targetPosition() + turn * JOG_PER_CLICK, stepRate());
}

// bite rules: the line hangs still, so any tug on the tip is a candidate
void updateTilt(unsigned long now) {
  int r = digitalRead(PIN_TILT);
  if (r != tiltRaw) { tiltRaw = r; tiltChangedAt = now; }
  bool listening = state == ARMED && now - armedAt >= ARM_SETTLE_MS;
  if (state == ARMED && now - armedAt < ARM_SETTLE_MS) tiltRest = tiltState;   // learn the rest position
  if (now - tiltChangedAt > 5 && tiltRaw != tiltState) {                       // 5 ms debounce
    tiltState = tiltRaw;
    flips++;
    if (listening && autoBite) {
      if (tapCount == 0 || now - tapFirstAt > TAP_WINDOW_MS) { tapCount = 0; tapFirstAt = now; }
      if (++tapCount >= TAP_EDGES) { reelIn("double tap"); return; }
    }
  }
  if (listening && autoBite) {
    if (tiltState != tiltRest) {
      if (!offRestSince) offRestSince = now;
      else if (now - offRestSince > HOLD_MS) reelIn("held pull");
    } else offRestSince = 0;
  }
}

// ---------- laptop commands ----------
void handleCommand(char* c) {
  long a = 0, b = 0;
  if      (!strcmp(c, "ARM"))    arm();
  else if (!strcmp(c, "DISARM")) disarm();
  else if (!strcmp(c, "PULL"))   reelIn("manual");
  else if (!strcmp(c, "BITE"))   { if (state == ARMED) reelIn("model"); }
  else if (sscanf(c, "AUTO %ld", &a) == 1) autoBite = a != 0;
  else if (!strcmp(c, "STOP"))   stopAll();
  else if (!strcmp(c, "RESET"))  { stopAll(); }
  else if (sscanf(c, "RATE %ld", &a) == 1) {
    reelRpm = constrain(a, 2L, 25L);
    if (motor.distanceToGo() != 0) motor.setMaxSpeed(stepRate());
    Serial.print("RATE "); Serial.print(reelRpm); Serial.println(" RPM");
  }
  else if (!strncmp(c, "TURNS ", 6) && atof(c + 6) > 0) { reelTurns = constrain((float)atof(c + 6), 0.25f, 50.0f); Serial.print("TURNS "); Serial.println(reelTurns); }
  else if (sscanf(c, "DIR %ld", &a) == 1)   { reelDir = a < 0 ? -1 : 1; Serial.print("DIR "); Serial.println(reelDir); }
  else if (sscanf(c, "JOG %ld", &a) == 1)   jog(constrain(a, -STEPS_PER_TURN * 10, STEPS_PER_TURN * 10));
  else if (sscanf(c, "WATER %ld %ld", &a, &b) == 2 && a > b && b >= 0 && a <= 1023) {
    WATER_ON = a; WATER_OFF = b;
    Serial.print("WATER thresholds on="); Serial.print(WATER_ON); Serial.print(" off="); Serial.println(WATER_OFF);
  }
  else Serial.println("ERR unknown command (try ARM, DISARM, PULL, STOP, RATE 14, TURNS 10, DIR -1, JOG 2048, WATER 110 60)");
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

// ---------- LED ----------
void updateLed(unsigned long now) {
  bool on = false;
  switch (state) {
    case STANDBY: on = (now / 1000) % 10 == 0; break;   // blip every 10 s
    case ARMED:   on = (now / 500) % 2; break;          // slow blink: waiting for a fish
    case REELING: on = true; break;                     // solid while reeling
    case LANDED:  on = (now / 100) % 2; break;          // fast flash: fish on!
  }
  digitalWrite(PIN_ALERT_LED, on);
}

// ---------- setup / loop ----------
void setup() {
  Serial.begin(115200);
  pinMode(PIN_ENC_A, INPUT_PULLUP); pinMode(PIN_ENC_B, INPUT_PULLUP); pinMode(PIN_ENC_SW, INPUT_PULLUP);
  pinMode(PIN_TILT, INPUT_PULLUP);
  pinMode(PIN_ALERT_LED, OUTPUT); pinMode(PIN_WATER_PWR, OUTPUT);
  encPrev = (digitalRead(PIN_ENC_A) << 1) | digitalRead(PIN_ENC_B);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_A), encISR, CHANGE);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_B), encISR, CHANGE);
  tiltState = tiltRaw = digitalRead(PIN_TILT);
  motor.setCurrentPosition(0);
  motor.disableOutputs();
  Serial.println("READY winch: STANDBY. Press = arm, a bite reels the line in, hold = stop");
}

void loop() {
  unsigned long now = millis();
  motor.run();                                   // non-blocking: at most one step per call

  if (state == REELING && motor.distanceToGo() == 0) {
    Serial.println("LANDED: line reeled in");
    setState(LANDED);                            // coils stay on so the fish doesn't pull the line back out
  }
  if (motorOn && state != LANDED && state != REELING && motor.distanceToGo() == 0) {
    motor.disableOutputs(); motorOn = false;     // cool motor, save battery
  }

  updateWater(now);
  updateButton(now);
  updateKnob();
  updateTilt(now);
  updateSerial();
  updateLed(now);

  if (now - sampleT >= 20) {                     // 50 Hz samples for the model
    sampleT = now;
    char s[40];
    snprintf(s, sizeof s, "S %d,%d,%d,%d,%d,%d", tiltState, flips, motor.distanceToGo() != 0, waterLevel, waterOk, state == ARMED);
    Serial.println(s);
    flips = 0;
  }

  if (now - statusT >= 250) {                    // 4 Hz status for the dashboard / Serial Monitor
    statusT = now;
    Serial.print("status state="); Serial.print(STATE_NAME[state]);
    Serial.print(" water="); Serial.print(waterLevel); Serial.print(waterOk ? "(wet)" : "(dry)");
    Serial.print(" tilt="); Serial.print(tiltState);
    Serial.print(" pos="); Serial.print(motor.currentPosition());
    Serial.print(" won="); Serial.print(WATER_ON); Serial.print(" woff="); Serial.print(WATER_OFF);
    Serial.print(" rpm="); Serial.print(reelRpm);
    Serial.print(" spt="); Serial.print(STEPS_PER_TURN);
    Serial.print(" turns="); Serial.print(reelTurns);
    Serial.print(" dir="); Serial.print(reelDir);
    Serial.print(" auto="); Serial.println(autoBite ? 1 : 0);
  }
}
