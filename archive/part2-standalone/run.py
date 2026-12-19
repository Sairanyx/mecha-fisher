"""Read-only LAN dashboard. Only the local process can send commands."""
import argparse, csv, json, sqlite3, time, threading
from collections import deque
from datetime import datetime
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from learn import parse,features

snapshot={}
LABELS=('idle','bite')
COUNTDOWN=3
requests=deque(maxlen=1)  # from the Record buttons, handled in the main loop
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
    def do_POST(self):
        # Only this laptop may record. The custom header stops other websites from posting here.
        ok=self.client_address[0]=='127.0.0.1' and self.headers.get('X-Mecha')=='1'
        what=self.path.removeprefix('/record/')
        if not ok or (what not in LABELS and self.path!='/undo'): return self.send_error(403)
        requests.append('undo' if self.path=='/undo' else what)
        self.send_response(204)
        self.end_headers()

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
    model=info=None
    if a.model:
        import joblib
        model=joblib.load(a.model)
        f=Path(a.model).with_suffix('.json')
        info=json.loads(f.read_text()) if f.exists() else None
    db=sqlite3.connect('simulation.db' if a.sim else 'rod.db')
    db.execute('create table if not exists events(ts text, event text, score real)')
    db.execute('create table if not exists trials(ts text, label text, file text, flips int, water int, kept int)')
    root=Path('trials-sim' if a.sim else 'trials')
    (root/'rejected').mkdir(parents=True,exist_ok=True)
    rec=None;note='Pick a movement to record.'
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
                    if rec: rec=None;note='Not saved: the laptop fell behind. Try again.'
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
            if requests:
                ask=requests.popleft()
                if rec: pass
                elif ask=='undo':
                    old=db.execute('select rowid,label,file from trials where kept=1 order by rowid desc limit 1').fetchone()
                    if old:
                        if (root/old[2]).exists(): (root/old[2]).rename(root/'rejected'/old[2])
                        db.execute('update trials set kept=0 where rowid=?',(old[0],));db.commit()
                        note=f'Removed the last {old[1]} clip.'
                elif not wet: note='Not recorded: put the probe in water first.'
                else: rec=dict(label=ask,go=now+COUNTDOWN,rows=[],last=None)
            if rec and now>=rec['go']:
                gap=rec['last'] is not None and now-rec['last']>.3
                rec['last']=now
                rec['rows'].append(row)
                if gap or m or not wet:
                    note='Not saved: '+('the signal dropped out' if gap else 'the motor moved' if m else 'the probe got dry')+'. Try again.'
                    rec=None
                elif len(rec['rows'])==100:
                    took=now-rec['go']
                    if a.sim or 1.7<took<2.4:
                        name=f"{rec['label']}_{time.time_ns()}.csv"
                        with (root/name).open('w',newline='') as f: csv.writer(f).writerows(rec['rows'])
                        flips=sum(x[1] for x in rec['rows'])
                        db.execute('insert into trials values(?,?,?,?,?,1)',(datetime.now().astimezone().isoformat(timespec='seconds'),
                            rec['label'],name,flips,round(sum(x[3] for x in rec['rows'])/100)))
                        db.commit()
                        note=f"Saved {rec['label']}: {flips} flips."
                        if rec['label']=='bite' and flips==0: note+=' The sensor missed the tugs: press Undo and try again.'
                    else: note=f'Not saved: 100 readings took {took:.1f} s instead of 2. Try again.'
                    rec=None
                    window.clear();hits=0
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
                    score=round(float(probs[list(model.classes_).index('bite')]),3)  # chance of a bite
                    candidate=score>=a.certainty
                else:
                    candidate=sum(x[1] for x in list(window)[-50:])>=4
                    label='bite' if candidate else ('movement' if any(x[1] for x in window) else 'idle')
                if rec: candidate=False  # practice tugs are not real bites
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
            clips=dict(db.execute('select label,count(*) from trials where kept=1 group by 1').fetchall())
            snapshot=dict(seen=now,info=info,clips=clips,note=note,rec=rec and dict(label=rec['label'],left=max(0,round(rec['go']-now,1))),sim=a.sim,mode='Random Forest' if model else 'Rules',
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
