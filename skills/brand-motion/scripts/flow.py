"""Orchestration locale. Les encodeurs, la scène et les contrôles restent indépendants."""
from pathlib import Path
import argparse, hashlib, json, math, os, shutil, subprocess, sys

HERE = Path(__file__).resolve().parent
PROFILES = ('social','shorts','hdr','sans-musique','prores')

def load(p):
    return json.loads(p.read_text(encoding='utf-8'))

def digest(files):
    h = hashlib.sha256()
    for p in sorted(set(files)):
        h.update(os.fsencode(str(p)) + b'\0')
        h.update(p.stat().st_size.to_bytes(8, 'big'))
        with p.open('rb') as f:
            for chunk in iter(lambda: f.read(1024**2), b''):
                h.update(chunk)
    return h.hexdigest()

def inputs(brief):
    c = load(brief)
    if not c.get('music') or not c.get('rhythm'):
        raise ValueError('Choisir le rythme et le son avant le rendu.')
    if c.get('score') or c.get('sync'):
        raise ValueError('Utiliser le brief source du mode continu.')
    yield brief
    yield from HERE.glob('*.py')
    yield HERE/'pq.cpp'
    for k in ('music','symbol'):
        if c[k] not in ('silence','sfx','ondee-waves'):
            yield brief.parent/c[k]
    for f in [*c['screens'], *c['art'], *c.get('fonts',{}).values()]:
        yield brief.parent/f
    for t in c.get('tracks',[]):
        if t['type']=='sequence':
            first=t.get('first',1)
            for i in range(math.ceil((t['out']-t['in'])*t.get('fps',60))):
                yield brief.parent/t['file'].format(frame=first+i)

def products(folder):
    return [p for p in folder.rglob('*') if p.is_file() and p!=folder/'.done']

def step(root,name,commands,dependencies=''):
    # Never overwrite interrupted work. Hash all completed outputs before reuse.
    n=1
    while True:
        folder=root/(name if n==1 else f'{name}-{n}')
        stamp=folder/'.done'
        if not folder.exists():
            folder.mkdir()
            break
        if stamp.is_file() and stamp.read_text()==dependencies+digest(products(folder)):
            print(name,'réutilisé',folder.name,flush=True)
            return folder
        n+=1
    log=folder/'run.log'
    with log.open('wb') as out:
        for tool,*args in commands(folder):
            ret=subprocess.run([sys.executable,str(HERE/tool),*map(str,args)],
                               stdout=out,stderr=subprocess.STDOUT)
            if ret.returncode:
                out.flush()
                with log.open('rb') as f:
                    f.seek(max(0,log.stat().st_size-640))
                    msg=f.read().decode('utf-8',errors='replace')
                raise RuntimeError(f'{log}\n{msg}')
    stamp.write_text(dependencies+digest(products(folder)))
    print(name,'terminé',folder.name,flush=True)
    return folder

def brief_report(p):
    d=load(p)
    for k in ('errors','review','holds','high_delta','time_gaps'):
        items=d.get(k)
        if items:
            print(p.parent.name,k,len(items),str(items[:3])[:180],flush=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['init','preview','export'])
    parser.add_argument('path',type=Path)
    parser.add_argument('--only',choices=PROFILES,nargs='+')
    parser.add_argument('--fresh',action='store_true',help='Ignorer le cache sans effacer les essais précédents')
    a=parser.parse_args()
    if a.action=='init':
        dest=a.path.resolve()
        dest.mkdir(parents=True,exist_ok=False)
        (dest/'media').mkdir()
        (dest/'scripts').mkdir()
        for f in [*HERE.glob('*.py'), HERE/'pq.cpp']:
            shutil.copy2(f,dest/'scripts'/f.name)
        shutil.copy2(HERE.parent/'assets/brief.json',dest/'brief.json')
        print(dest/'brief.json')
        return
    brief=a.path.resolve()
    key=digest(inputs(brief))
    runs=brief.parent/'renders'
    root=runs/key[:16]
    if a.fresh:
        import time
        root=runs/(key[:16]+'-'+str(time.time_ns()))
    root.mkdir(exist_ok=True,parents=True)
    print(root,flush=True)
    score=step(root,'montage',lambda d:[('score.py',brief,d/'data')])/'data'
    ready=score/'ready.json'
    dep=(score.parent/'.done').read_text()
    events=load(score/'timeline.json')['events']
    print('Contacts (s)', ' '.join(f"{e['name']}={e['contact']:.3f}" for e in events)[:350])
    if a.action=='preview':
        preview=step(root,'preview',lambda d:[
            ('studio.py',ready,d/'board.jpg','--preset','board'),
            ('studio.py',ready,d/'draft.mp4','--preset','draft'),
            ('raccords.py',ready,d/'draft.mp4',d/'joins')],dep)
        brief_report(preview/'joins/joins.json')
        return
    for name in dict.fromkeys(a.only or PROFILES):
        preset='social' if name=='sans-musique' else name
        config=score/'sans-musique.json' if name=='sans-musique' else ready
        def jobs(d):
            target=d/(name+('.mov' if preset=='prores' else '.mp4'))
            yield 'studio.py',config,target,'--preset',preset
            yield 'quality.py',target,d/'qa','--expect',preset
            yield 'raccords.py',config,target,d/'joins'
        folder=step(root,name,jobs,dep)
        report=folder/'qa/quality.json'
        q=load(report)
        print(f"{q['width']}×{q['height']} {q['fps']:g} fps {q['seconds']:g} s",q.get('sound'))
        brief_report(report)
        brief_report(folder/'joins/joins.json')

if __name__=='__main__':
    try:main()
    except (OSError,ValueError,RuntimeError,KeyError) as err:
        sys.exit(str(err)[-900:])
