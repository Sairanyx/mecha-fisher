"""Synthetic smoke test. Never touches serial or the user's model."""
from pathlib import Path
from tempfile import TemporaryDirectory
from learn import features, train, parse
import joblib
assert parse("1,2,0,456")== (1,2,0,456,1,0)
assert parse("READY") is None
with TemporaryDirectory() as folder:
    root=Path(folder)
    for name,period in zip(['idle','rock','flutter','handling','bite'],[200,45,32,55,8]):
        for n in range(6):
            rows=[((i+n)//period%2,int(i>0 and (i+n)%period==0),0,455,1,0) for i in range(100)]
            (root/f'{name}_{n}.csv').write_text(''.join(','.join(map(str,r))+'\n' for r in rows))
    train(False,root,root/'test.pkl')
    assert joblib.load(root/'test.pkl').predict([features(rows)])[0]=='bite'
print('Synthetic pipeline passed. No field accuracy measured.')
