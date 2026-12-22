import ctypes as c,random,time
def measure(d,base,name):
 z=c.CDLL('libzstd.so.1')
 l=c.CDLL('liblz4.so.1')
 def pack(b):
  buf=c.create_string_buffer(2*len(b)+1024)
  a=z.ZSTD_compress(buf,len(buf),b,len(b),3)
  h=l.LZ4_compress_default(b,buf,len(b),len(buf))
  assert 0<a<=len(buf) and h>0
  return len(b),a,h
 bodies=[pack(b.encode()) for b, in d.execute('select body from executable_body_fts')]
 print(name,'raw/zstd/lz4',list(map(sum,zip(*bodies))))
 for stage in ['main','post']:
  for query in ['select count(*) from %s.nodes where parent_id is not null and parent_id not in (select id from %s.nodes)','select count(*) from %s.executable_body_fts where node_id not in (select id from %s.nodes)','select count(*) from %s.ambiguous_calls,json_each(candidate_node_ids) where json_each.value not in (select id from %s.nodes)']:
   print(stage,query.split('.')[1].split()[0],d.execute(query%(stage,stage)).fetchone()[0])
  print(stage,'integrity',d.execute('pragma '+stage+'.quick_check').fetchone())
 for label,params,sql in [
 ('leaf','select distinct reference_leaf from unresolved_refs where reference_kind="calls" order by 1',["select from_node_id,reference_name,line,col,file_path from unresolved_refs where reference_leaf=? and reference_kind='calls'","select b.id,n.n,l,c,path from names n join r on n.i=r.n join ids b on b.i=r.src join paths on paths.i=r.f where n.leaf=? and r.k='calls'"]),
 ('inbound','select distinct target from edges order by 1',['select source,kind,line,resolved_by from edges where target=?','select b.id,k,l,v from ids x join e on e.t=x.i join ids b on b.i=e.s where x.id=?'])]:
  args=random.Random(44).choices(list(d.execute(params)),k=510)
  result=[]
  for q in sql:
   times=[];res=[]
   for arg in args:
    t=time.perf_counter_ns()
    v=d.execute(q,arg).fetchall()
    times.append((time.perf_counter_ns()-t)/1000)
    res.append(sorted(v,key=repr))
   result.append(res)
   print(label,[sorted(times[10:])[k] for k in [249,474,494]])
  assert result[0]==result[1]
