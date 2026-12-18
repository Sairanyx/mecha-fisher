"""Read-only LAN dashboard. Only the local process can send commands."""
import argparse, json, sqlite3, time, threading
from collections import deque
from datetime import datetime
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from learn import parse,features

snapshot={}
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_GET(self):
        if self.path in ('/','/phone'):
            data=Path('dashboard.html' if self.path=='/' else 'index.html').read_bytes()
            kind='text/html; charset=utf-8'
        elif self.path=='/state':
            data=json.dumps(dict(snapshot,online=time.monotonic()-snapshot.get('seen',-100)<1)).encode()
            kind='application/json'
        else: return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type',kind)
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)

def sim(i):
    k=i%700
    t=int((100<=k<300 and k%100>=50) or (400<=k<460 and k%20<10))
    return t,0,0,450 if k>=50 else 0,int(k>=50),0

def main():
    global snapshot
    p=argparse.ArgumentParser()
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--sim',action='store_true')
    g.add_argument('--port')
    p.add_argument('--model')
    p.add_argument('--certainty',type=float,default=.9,help='model score needed for a bite, 0-1')
    p.add_argument('--enable-pull',action='store_true')
    p.add_argument('--lan',action='store_true')
    p.add_argument('--http',type=int,default=8000)
    a=p.parse_args()
    if a.sim and a.enable_pull: p.error('Simulator never drives hardware')
    model=None
    if a.model:
        import joblib
        model=joblib.load(a.model)
    db=sqlite3.connect('simulation.db' if a.sim else 'rod.db')
    db.execute('create table if not exists events(ts text, event text, score real)')
    def log(msg,score=None):
        stamp=datetime.now().astimezone().isoformat(timespec='seconds')
        db.execute('insert into events values(?,?,?)',(stamp,msg,score))
        db.commit()
        print(stamp,msg,score,flush=True)
    server=ThreadingHTTPServer(('0.0.0.0' if a.lan else '127.0.0.1',a.http),Handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    print(f'Open http://127.0.0.1:{a.http}',flush=True)
    dev=None
    if a.port:
        import serial
        dev=serial.Serial(a.port,115200,timeout=.25)
        dev.write(b'X')
    window=deque(maxlen=100)
    trace=deque(maxlen=300)
    i=prev=hits=0
    last=calc=ping=cool=0
    waswet=wasarmed=False
    label='waiting';score=None
    try:
        while True:
            if dev:
                line=dev.readline().decode(errors='ignore').strip()
                if line in ('START','DONE','NO_MOTOR'):
                    log('Board '+line); continue
                row=parse(line)
                if not row: continue
                if dev.in_waiting>500:
                    dev.write(b'X');dev.reset_input_buffer();window.clear();hits=0
                    continue
            else:
                time.sleep(.02)
                row=sim(i)
                row=(row[0],int(row[0]!=prev),*row[2:])
            now=time.monotonic()
            t,e,m,w,wet,armed=row
            if now-last>.3 or armed!=wasarmed or wet!=waswet or m or not wet:
                window.clear();hits=0;label='settling';score=None
                if now-last>.3 and dev: dev.write(b'X')
            if wet!=waswet: log('Probe wet' if wet else 'Probe dry')
            if armed!=wasarmed: log('Armed' if armed else 'Disarmed')
            waswet,wasarmed,last,prev=wet,armed,now,t
            if dev and a.enable_pull and now-ping>.2:
                dev.write(b'P');ping=now
            trace.append((t,w,e))
            i+=1
            if not wet: label='dry'
            elif m: label='motor active'
            elif now<cool: label='check line'
            else: window.append(row)
            if now-calc<.24: continue
            calc=now
            if len(window)==100:
                if model is not None:
                    probs=model.predict_proba([features(window)])[0]
                    label=str(model.classes_[probs.argmax()])
                    score=round(float(max(probs)),3)
                    candidate=label=='bite' and score>=a.certainty
                else:
                    candidate=sum(x[1] for x in list(window)[-50:])>=4
                    label='bite' if candidate else ('movement' if any(x[1] for x in window) else 'idle')
                hits=hits+1 if candidate else 0
                if hits>=2:
                    log('Possible bite',score)
                    if armed and a.enable_pull and dev and time.monotonic()-now<.2:
                        dev.write(b'H');log('Pull requested')
                    cool=now+4;window.clear();hits=0
            elif wet and not m and now>=cool: label='settling'
            events=db.execute('select rowid,ts,event,score from events order by rowid desc limit 10').fetchall()
            count,latest=db.execute("select count(*),max(rowid) from events where event='Possible bite'").fetchone()
            hours=db.execute("select substr(ts,1,13),count(*) from events where event='Possible bite' group by 1 order by 1 desc limit 6").fetchall()
            snapshot=dict(seen=now,sim=a.sim,mode='Random Forest' if model else 'Rules',
                water=w,wet=wet,armed=armed,pull=a.enable_pull,trace=list(trace),label=label,
                score=score,certainty=a.certainty,n=i,moving=m,events=events,count=count,latest=latest,hours=hours,alert=now<cool)
    finally:
        if dev:
            try: dev.write(b'X')
            finally: dev.close()
        db.close();server.shutdown()

if __name__=='__main__':
    try: main()
    except KeyboardInterrupt: pass
