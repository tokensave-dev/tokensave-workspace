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
for name in sys.argv[2:]:
 root=base/name
 home=base/(name+'-home')
 home.mkdir(exist_ok=True)
 os.environ.update(HOME=str(home),TMPDIR=str(home),XDG_CONFIG_HOME=str(home))
 sp.run(["git","init","-q"],cwd=root,check=True)
 (home/".tokensave").mkdir(exist_ok=True)
 (home/".tokensave/config.toml").write_text("upload_enabled = false\n")
 log=base/(name+'.log')
 state=root/'.tokensave'
 print(name,size(root),run('init','--no-git-hook','--cpu-usage','balanced'),size(home),flush=True)
