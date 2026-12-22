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
 shutil.copyfile(db,base/(name+'.db'))
 def counts():
  with sqlite3.connect('file:'+str(db)+'?mode=ro',uri=True) as d:
   return [d.execute('select count(*) from '+t).fetchone()[0] for t in ['nodes','edges','unresolved_refs','ambiguous_calls','executable_body_fts']]+[d.execute('pragma freelist_count').fetchone()[0]]
 with sqlite3.connect('file:'+str(db)+'?mode=ro',uri=True) as d:
  f=root/d.execute("select path from files where path like '%.rs' order by size desc limit 1").fetchone()[0]
 del d
 old=f.read_bytes()
 print(name,f.relative_to(root),len(old),counts(),flush=True)
 for i in range(13):
  if i:f.write_bytes(old+(b'\npub fn storage_probe_marker() {}\n' if i%2 else b''))
  print(name,i,run('sync'),counts(),flush=True)
