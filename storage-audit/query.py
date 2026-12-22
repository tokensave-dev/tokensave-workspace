import os,sys,time,json,sqlite3,subprocess as sp,statistics as st
from pathlib import Path
base=Path(sys.argv[1])
import re,random
for name in sys.argv[2:]:
 root=base/name
 home=base/(name+'-home')
 os.environ.update(HOME=str(home),TMPDIR=str(home),XDG_CONFIG_HOME=str(home))
 p=sp.Popen(['tokensave','serve','--path',str(root)],cwd=root,stdin=-1,stdout=-1,stderr=open(base/(name+'.err'),'w'),text=True)
 def send(method,params,id=1):
  req=dict(jsonrpc='2.0',method=method,params=params)
  if id:req.update(id=id)
  print(json.dumps(req),file=p.stdin,flush=True)
  if id:
   while True:
    r=json.loads(p.stdout.readline())
    if r.get('id')==id:return r['result']
 send('initialize',dict(protocolVersion='2025-03-26',capabilities={},clientInfo=dict(name='audit',version='1')))
 send('notifications/initialized',{},0)
 d=sqlite3.connect(str(base/(name+'.db')))
 cases=[]
 for path, in d.execute("select path from files where kind='code' order by path"):
  for sym in re.findall(r'(?m)^\s*(?:pub(?:\(crate\))? +)?(?:async +)?(?:fn|function|def) +([A-Za-z_]\w{6,})\s*\(', (root/path).read_text(errors='replace')):
   cases.append((sym,path))
 random.Random(42).shuffle(cases)
 cases=cases[:100]
 times=[];miss=[]
 for i in range(310):
  sym,path=cases[i%len(cases)]
  t=time.perf_counter()
  r=send('tools/call',dict(name='tokensave_search',arguments=dict(query=sym)),i+2)
  elapsed=(time.perf_counter()-t)*1000
  s=r['content'][0]['text']
  if i==0:print(name,len(cases),s[:170],flush=True)
  if i>=10:
   times.append(elapsed)
   if path not in s or sym not in s:miss.append(sym)
 print(name,[round(sorted(times)[k],3) for k in (149,284,296)],len(miss),sorted(set(miss))[:8],flush=True)
 p.stdin.close();p.wait(timeout=20)
