import ast,json,statistics as st,sys,sqlite3
from pathlib import Path
base=Path(sys.argv[1])
a=Path(__file__).parent
for n in ['plugins','benchmarks','core','stdlib']:
 d=sqlite3.connect('file:'+str(base/(n+'.db'))+'?immutable=1',uri=True)
 def one(q):return d.execute(q).fetchone()[0]
 b=one('pragma page_count')*8192
 f=one("select count(*) from files where kind='code'")
 v=one('select count(*) from nodes')
 e=one('select count(*) from edges')
 s=one("select sum(size) from files where kind='code'")
 j=json.loads((a/(n+'.json')).read_text())
 x=j['initial'];m=j['projection']
 def total(y,keys):return sum(y[k][0] for k in keys)
 old=total(x,[k for k in x if any(z in k for z in ['unresolved_refs','edges','ambiguous_calls'])])
 new=total(m,set(m)-{'sqlite_schema','con','cf'})
 con=total(x,[k for k in x if 'ambiguous_calls' in k]+['idx_nodes_file_path'])-total(m,['sets','sqlite_autoindex_sets_1','cf','con'])
 print(n,b,round(b/s,2),[round(b/i) for i in [f,v,e]],'edgegroup',round(total(x,[k for k in x if 'edges' in k])/e,2),'con%,balanced%,integrated%',*[round(100*t/b,2) for t in (con,old-new,old-new+total(m,['ids','paths','sqlite_autoindex_ids_1','sqlite_autoindex_paths_1']))],'newDB',b-old+new,'initial free',one('pragma freelist_count'))
 print('node kinds',d.execute('select kind,count(*) from nodes group by kind order by 2 desc limit 4').fetchall())
 print('table indexes',sum(v[0] for k,v in x.items() if k.startswith(('sqlite_autoindex','idx_'))),'body',x['executable_body_fts_content'][0],'path',x['idx_nodes_file_path'][0])
 times=[ast.literal_eval(l[l.index('['):l.index(']')+1]) for l in (a/('python.txt' if n=='stdlib' else 'cycles.txt')).read_text().splitlines() if l.startswith(n+' ') and l.split()[1].isdigit() and 0<int(l.split()[1])<=12]
 print('sync median,peak rss,peak state',st.median(r[0] for r in times),max(r[1] for r in times),max(r[3] for r in times))
 for t in ['writes','small']:
  w=[list(map(int,l.split()[1:])) for l in (a/(t+'.txt')).read_text().splitlines() if l.startswith(n+' ') and l.split()[1].isdigit() and int(l.split()[1])]
  if w: print(t,st.median(r[1] for r in w),max(r[2] for r in w),w[-1][3])
