import sqlite3,sys,collections,random,time,ast
from pathlib import Path
base=Path(sys.argv[1])
views=ast.literal_eval(next(l.split('views=')[1] for l in Path(__file__).with_name('model.py').read_text().splitlines() if l.startswith(' views=')))
for name in ['plugins','benchmarks','core','stdlib']:
 def db(s):
  return sqlite3.connect('file:'+str(base/(name+'.'+s))+'?immutable=1',uri=True)
 a,b,c=db('control'),db('balanced'),db('conservative')
 for t,q in views.items():
  expected=collections.Counter(a.execute('select * from '+t))
  assert expected==collections.Counter(b.execute(q))
  if t=='ambiguous_calls':assert expected==collections.Counter(c.execute('select src,n,f,l,sets.j from con join sets on sets.i=con.j'))
 print(name,'roundtrip OK')
 for label,params,sql in [
 ('leaf','select distinct reference_leaf from unresolved_refs where reference_kind="calls" order by 1',["select from_node_id,reference_name,line,col,file_path from unresolved_refs where reference_leaf=? and reference_kind='calls'","select b.id,n.n,l,c,path from names n join r on n.i=r.n join ids b on b.i=r.src join paths on paths.i=r.f where n.leaf=? and r.k='calls'"]),
 ('inbound','select distinct target from edges order by 1',['select source,kind,line,resolved_by from edges where target=?','select b.id,k,l,v from ids x join e on e.t=x.i join ids b on b.i=e.s where x.id=?']),
 ('file','select distinct file_path from nodes order by 1',['select id from nodes where file_path=?']*2)]:
  args=random.Random(44).choices(list(a.execute(params)),k=1010)
  times=[[],[]]
  for i,arg in enumerate(args):
   result=[]
   for j in [i%2,1-i%2]:
    d=[a,c if label=='file' else b][j]
    q=sql[j]
    t=time.perf_counter_ns()
    v=d.execute(q,arg).fetchall()
    times[j].append((time.perf_counter_ns()-t)/1000)
    result.append(sorted(v,key=repr))
   assert result[0]==result[1]
  print(label,[[sorted(x[10:])[k] for k in [499,949,989]] for x in times],flush=True)
