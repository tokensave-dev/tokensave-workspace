import sqlite3,sys,json,statistics,collections,time,hashlib
from pathlib import Path
base=Path(sys.argv[1])
out=Path(__file__).parent
for name in ['plugins','benchmarks','core','stdlib']:
 d=sqlite3.connect('file:'+str(base/(name+'.db'))+'?mode=ro',uri=True)
 def rows(q):return d.execute(q).fetchall()
 def one(q):return rows(q)[0]
 def stats(schema='main'):
  return {r[0]:r[1:] for r in rows(f"select name,sum(pgsize),sum(payload),sum(unused),sum(pagetype='overflow') from dbstat('{schema}') group by name")}
 s=stats()
 cols={t:dict(zip([c[1] for c in rows('pragma table_info('+t+')')],one('select '+','.join('sum(length(cast('+c[1]+' as blob)))' for c in rows('pragma table_info('+t+')'))+' from '+t))) for t in ['nodes','edges','unresolved_refs','ambiguous_calls','executable_body_fts']}
 files=rows("select path,size from files where kind='code'")
 print(name,'db',(base/(name+'.db')).stat().st_size,'code',len(files),sum(x[1] for x in files),collections.Counter(Path(p).suffix for p,_ in files).most_common(6))
 print('counts',[(t,one('select count(*) from '+t)[0]) for t in [*cols,'vectors','read_cache','node_fingerprints','trait_dispatch_callers']])
 print('refs',one('select count(distinct reference_name),sum(reference_name=reference_leaf),count(distinct reference_leaf) from unresolved_refs'),'sets',one('select count(distinct candidate_node_ids) from ambiguous_calls'))
 d.executescript(f"""
 attach 'file:{base}/{name}.projection?mode=rwc' as m;
 pragma m.page_size=8192;
 create table m.ids(i integer primary key,id text unique);
 insert into ids(id) select id from nodes;
 create table m.paths(i integer primary key,path text unique);
 insert into paths(path) select path from files;
 create table m.names(i integer primary key,n text unique,leaf text);
 insert into names(n,leaf) select distinct reference_name,reference_leaf from unresolved_refs;
 create index m.nl on names(leaf);
 create table m.r(id integer primary key,src int,n int,k text,l int,c int,f int);
 insert into r select u.id,a.i,b.i,u.reference_kind,u.line,u.col,p.i from unresolved_refs u join ids a on a.id=u.from_node_id join names b on b.n=u.reference_name join paths p on p.path=u.file_path;
 create index m.rs on r(src);
 create index m.rn on r(n);
 create index m.rf on r(f);
 create table m.e(id integer primary key,s int,t int,k text,l int,v int);
 insert into e select u.id,a.i,b.i,u.kind,u.line,u.resolved_by from edges u join ids a on a.id=u.source join ids b on b.id=u.target;
 create index m.es on e(s,k);
 create index m.et on e(t,k);
 create index m.ek on e(k);
 create unique index m.eu on e(s,t,k,coalesce(l,-1));
 create table m.sets(i integer primary key,j text unique);
 insert into sets(j) select distinct candidate_node_ids from ambiguous_calls;
 create table m.a(src int,n text,f int,l int,j int,primary key(src,n,l)) without rowid;
 insert into a select b.i,u.reference_name,p.i,u.line,c.i from ambiguous_calls u join ids b on b.id=u.from_node_id join paths p on p.path=u.file_path join sets c on c.j=u.candidate_node_ids;
 create index m.af on a(f);
 create table m.con(src text,n text,f text,l int,j int,primary key(src,n,l)) without rowid;
 insert into con select from_node_id,reference_name,file_path,line,c.i from ambiguous_calls join sets c on c.j=candidate_node_ids;
 create index m.cf on con(f);
 """)
 views={'unresolved_refs':'select r.id,b.id,names.n,leaf,k,l,c,path from r join ids b on b.i=r.src join names on names.i=r.n join paths on paths.i=r.f','edges':'select e.id,b.id,x.id,k,l,v from e join ids b on b.i=e.s join ids x on x.i=e.t','ambiguous_calls':'select b.id,a.n,path,l,sets.j from a join ids b on b.i=a.src join paths on paths.i=a.f join sets on sets.i=a.j'}
 for t,q in views.items():
  assert one('select count(*) from '+t)==one('select count(*) from ('+q+')')
  assert not rows('select * from '+t+' except '+q+' limit 1'), (t,rows('select * from '+t+' except '+q+' limit 1'),rows(q+' limit 1'))
 m=stats('m')
 print('pages',one('pragma m.page_size'),one('pragma m.page_count'),sum(x[0] for x in m.values()))
 def group(k):
  return next((t for t in ['unresolved_refs','edges','ambiguous_calls','executable_body_fts','nodes_fts','nodes'] if t in k),'other')
 g=collections.Counter()
 for k,v in s.items():g[group(k)]+=v[0]
 print(g,'unused',sum(x[2] for x in s.values()))
 print('model',sum(x[0] for k,x in m.items() if k not in ['ids','paths','sqlite_autoindex_ids_1','sqlite_autoindex_paths_1','sqlite_schema','con','cf']), 'con',sum(m[k][0] for k in ['con','cf','sets','sqlite_autoindex_sets_1']))
 print('mapping',sum(m[k][0] for k in ['ids','paths','sqlite_autoindex_ids_1','sqlite_autoindex_paths_1']))
 d.execute("attach ? as post",('file:'+str(base/name/'.tokensave/beta/tokensave.db')+'?mode=ro',))
 post=stats('post')
 print('post',one('pragma post.page_count'),one('pragma post.freelist_count'),sorted([(v[0]-s.get(k,[0])[0],k) for k,v in post.items()],reverse=True)[:5])
 for t,c in [('edges','source,target,kind,line,resolved_by'),('unresolved_refs','from_node_id,reference_name,reference_leaf,reference_kind,line,col,file_path'),('ambiguous_calls','*'),('executable_body_fts','*')]:
  def bag(prefix):return collections.Counter(hashlib.sha256(repr(x).encode()).digest() for x in d.execute('select '+c+' from '+prefix+t))
  a,b=bag('main.'),bag('post.')
  print(t,(a-b).total(),(b-a).total())
 (out/(name+'.json')).write_text(json.dumps(dict(initial=s,post=post,projection=m,logical=cols),indent=1))
 from probe import measure
 measure(d,base,name)
