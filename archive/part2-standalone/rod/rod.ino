// Mecha-Fisher bench demo, UNO R4 Minima. No external libraries.
// D4 momentary button to GND. External regulated 5 V to ULN2003, common GND.
const bool MOTOR = true;   // false = detect only, never move
const int WET = 110, DRY = 60; // same as firmware/ice_winch; calibrate with your probe
const int STEPS = 1024; // half steps per pull, 4096 = one turn. Negative reverses the direction
const int PULLS = 2;   // how many pulls per bite (1 or 2)
const int PAUSE = 500; // ms between pulls
const int coil[] = {8,9,10,11};
const byte seq[] = {1,3,2,6,4,12,8,9};
int phase=0, left=0, pulls=0, level=0, tilt, raw, edges=0;
bool wet=false, armed=false, pressed=false, linked=false;
unsigned long lastPing=0, tick=0, changed=0, stepped=0, buttonAt=0, waitFrom=0;
void stopRig(){
  left=0; pulls=0; armed=false;
  for(int p:coil) digitalWrite(p,LOW);
  digitalWrite(LED_BUILTIN,LOW);
}
void setup(){
  Serial.begin(115200);
  pinMode(4,INPUT_PULLUP); pinMode(5,INPUT_PULLUP);
  pinMode(7,OUTPUT); digitalWrite(7,HIGH); // water probe VCC, same wiring as firmware/ice_winch
  pinMode(LED_BUILTIN,OUTPUT);
  for(int p:coil) pinMode(p,OUTPUT);
  stopRig();
  tilt=raw=digitalRead(5);
  tick=millis();
}
void loop(){
  unsigned long now=millis();
  if(now-tick>=20){
    tick=now;
    level=analogRead(A0);
    wet = wet ? level>DRY : level>=WET;
    if(!wet || now-lastPing>1000){
      if(now-lastPing>1000) linked=false;
      stopRig();
    }
    Serial.print(tilt); Serial.print(',');
    Serial.print(edges); Serial.print(',');
    Serial.print(left>0 ? 1:0); Serial.print(',');
    Serial.print(level); Serial.print(',');
    Serial.print(wet?1:0); Serial.print(',');
    Serial.println(armed?1:0);
    edges=0;
  }
  int r=digitalRead(5);
  if(r!=raw){raw=r; changed=now;}
  if(raw!=tilt && now-changed>=5){tilt=raw; edges++;}
  bool down=digitalRead(4)==LOW;
  if(down!=pressed && now-buttonAt>=60){
    pressed=down; buttonAt=now;
    if(down){
      if(armed || left) stopRig();
      else if(wet && linked){armed=true; digitalWrite(LED_BUILTIN,HIGH);}
    }
  }
  while(Serial.available()){
    char cmd=Serial.read();
    if(cmd=='P'){lastPing=now;linked=true;}
    if(cmd=='X'){linked=false;stopRig();}
    if(cmd=='H' && armed && wet && linked && !left){
      stopRig();
      if(MOTOR){pulls=PULLS;left=abs(STEPS);waitFrom=now-PAUSE;Serial.println("START");}
      else Serial.println("NO_MOTOR");
    }
  }
  if(left && now-waitFrom>=(unsigned long)PAUSE && now-stepped>=2){
    stepped=now;
    phase=(phase+(STEPS>0?1:7))%8;
    for(int i=0;i<4;i++) digitalWrite(coil[i],(seq[phase]>>i)&1);
    if(--left==0){
      if(--pulls>0){left=abs(STEPS);waitFrom=now;} // left stays >0, so every stop check still works
      else {stopRig();Serial.println("DONE");}
    }
  }
}
