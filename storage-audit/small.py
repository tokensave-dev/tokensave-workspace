import os,sys,time,json,sqlite3,subprocess as sp,statistics as st
from pathlib import Path
base=Path(sys.argv[1])
def size(p):
 return sum(f.stat().st_size for f in p.rglob('*') if f.is_file())
def run(*args):
 t=time.monotonic()
 with log.open('ab') as out:
  p=sp.Popen(['/usr/bin/time','-f','%M %O','-o',str(base/'time'),'tokensave',*args],cwd=root,stdout=out,stderr=out)
  peak=0
  while p.poll()==None:
   try:peak=max(peak,size(state))
   except FileNotFoundError:pass
   time.sleep(.01)
  assert not p.returncode, log
 return [round(time.monotonic()-t,3),*(map(int,(base/'time').read_text().split())),peak,size(state)]
import shutil
for name in sys.argv[2:]:
 root=base/name
 home=base/(name+'-home')
 os.environ.update(HOME=str(home),TMPDIR=str(home),XDG_CONFIG_HOME=str(home))
 log=base/(name+'.log')
 state=root/'.tokensave'
 db=state/'beta/tokensave.db'
 with sqlite3.connect('file:'+str(base/(name+'.db'))+'?mode=ro',uri=True) as d:
  f=root/d.execute("select path from files where path like '%.rs' and size between 1000 and 8000 order by size asc limit 1").fetchone()[0]
 old=f.read_bytes()
 print(name,f.relative_to(root),len(old),flush=True)
 for i in range(5):
  if i:f.write_bytes(old+(b'\npub fn storage_probe_marker() {}\n' if i%2 else b''))
  with log.open('ab') as out:
   p=sp.Popen(['tokensave','sync'],cwd=root,stdout=out,stderr=out)
   peak=w=0
   while p.poll()==None:
    try:
     w=max(w,int(Path(f'/proc/{p.pid}/io').read_text().split('wchar: ')[1].split()[0]))
     peak=max(peak,size(state)-db.stat().st_size)
    except OSError:pass
    time.sleep(.002)
   assert p.returncode==0
  print(name,i,w,peak,db.stat().st_size,size(state)-db.stat().st_size,flush=True)
