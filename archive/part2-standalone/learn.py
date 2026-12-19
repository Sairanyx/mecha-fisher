"""Independent two-second trials. Capture without sending any motor commands."""
import csv, json, time, argparse, statistics as stats
from pathlib import Path

def parse(line):
    try:
        row=tuple(map(int,line.strip().split(',')))
        if len(row) in (4,6) and row[0] in (0,1) and row[1]>=0 and 0<=row[3]<=1023:
            if len(row)==4: return (*row,int(row[3]>=300),0)
            if row[4] in (0,1) and row[5] in (0,1): return row
    except ValueError:
        pass

def features(rows):
    t,e,_,w,*_=zip(*rows)
    flips=[i for i,x in enumerate(e) if x]
    gaps=[j-i for i,j in zip(flips,flips[1:])] or [0]
    bounds=[0]+flips+[len(t)]
    return [sum(e),stats.mean(gaps),stats.pstdev(gaps),
            max(j-i for i,j in zip(bounds,bounds[1:])),stats.mean(t),
            max(sum(e[i:i+10]) for i in range(len(e)-9)),stats.pstdev(w)]

def collect(port,n):
    import serial
    root=Path('trials')
    root.mkdir(exist_ok=True)
    with serial.Serial(port,115200,timeout=.25) as dev:
        time.sleep(2)
        dev.write(b'X')
        for k in range(n):
            for label in ('idle','bite'):
                input(f'{k+1}/{n} • {label} • Enter when ready ')
                time.sleep(.5)
                dev.reset_input_buffer()
                print('GO',flush=True)
                rows=[]
                start=time.monotonic()
                while len(rows)<100 and time.monotonic()-start<4:
                    row=parse(dev.readline().decode(errors='ignore'))
                    if row: rows.append(row)
                if len(rows)!=100 or not 1.7<time.monotonic()-start<2.4 or any(r[2] or not r[4] for r in rows):
                    print('Skipped. Check 50 Hz, wet probe and idle motor.')
                    continue
                with (root/f'{label}_{time.time_ns()}.csv').open('w',newline='') as f:
                    csv.writer(f).writerows(rows)
                print('Saved. Flips',features(rows)[0])

def train(split=False,root=Path('trials'),out='rod.pkl'):
    import joblib
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import classification_report,confusion_matrix
    x,y,xt,yt=[],[],[],[]
    skipped=0
    for label in ('idle','bite'):
        files=sorted(root.glob(label+'_*.csv'))
        if label=='bite':
            # A bite without flips was missed by the tilt sensor. Keeping it teaches the model water ripples instead.
            good=[f for f in files if any(parse(s)[1] for s in f.read_text().splitlines())]
            skipped=len(files)-len(good);files=good
        if len(files)<5: raise SystemExit(f'Need 5+ good trials each. {label} has {len(files)}')
        hold=max(1,len(files)//4)
        for i,path in enumerate(files):
            rows=[parse(s) for s in path.read_text().splitlines()]
            assert len(rows)==100 and all(rows),path
            target=label if split or label in ('idle','bite') else 'disturbance'
            a,b=(xt,yt) if i>=len(files)-hold else (x,y)
            a.append(features(rows)); b.append(target)
    clf=RandomForestClassifier(n_estimators=100,max_depth=8,class_weight='balanced',random_state=42)
    clf.fit(x,y)
    pred=clf.predict(xt)
    print(classification_report(yt,pred,zero_division=0))
    print('Rows actual, columns predicted',clf.classes_)
    print(confusion_matrix(yt,pred,labels=clf.classes_))
    joblib.dump(clf,out)
    bites=[p for t,p in zip(yt,pred) if t=='bite'];others=[p for t,p in zip(yt,pred) if t!='bite']
    info=dict(trained=len(x),skipped=skipped,bites=len(bites),found=bites.count('bite'),
        others=len(others),false_alarms=others.count('bite'))
    Path(out).with_suffix('.json').write_text(json.dumps(info))
    print('Bite clips skipped because the sensor saw no flips:',skipped)
    print('Saved',out,'using training trials only.')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['collect','train'])
    p.add_argument('--port')
    p.add_argument('--rounds',type=int,default=10)
    p.add_argument('--split',action='store_true')
    a=p.parse_args()
    if a.action=='train': train(a.split)
    elif a.port: collect(a.port,a.rounds)
    else: p.error('Use --port COM5 or your actual port')
