from pathlib import Path
import sqlite3,sys,shutil,time,statistics
base=Path(sys.argv[1])
for n in ('plugins','benchmarks','core','stdlib'):
 src=base/(n+'.db')
 for variant in ('control','conservative','balanced'):
  target=base/(n+'.'+variant)
  assert not target.exists()
  shutil.copyfile(src,target)
  d=sqlite3.connect(target)
  d.execute('pragma temp_store=memory')
  d.execute("attach ? as m",(str(base/(n+'.projection')),))
  d.execute('pragma journal_mode=delete')
  d.execute('pragma foreign_keys=off')
  if variant!='control':
   tables=['con','sets'] if variant=='conservative' else ['ids','paths','r','names','sets','a','e']
   d.execute('drop table ambiguous_calls')
   if variant=='balanced':
    d.execute('drop table unresolved_refs')
    d.execute('drop table edges')
   else:d.execute('drop index idx_nodes_file_path')
   for t in tables:
    for sql, in d.execute("select sql from m.sqlite_master where tbl_name=? and type='table'",(t,)):
     d.execute(sql)
    d.execute(f'insert into main.{t} select * from m.{t}')
    for sql, in d.execute("select sql from m.sqlite_master where tbl_name=? and type='index' and sql is not null",(t,)):
     d.execute(sql)
  d.commit()
  d.execute('detach m')
  d.execute('vacuum into ?', (str(target)+'.packed',))
  d.close()
  Path(str(target)+'.packed').replace(target)
  d=sqlite3.connect(target)
  print(n,variant,target.stat().st_size,round(100*(1-target.stat().st_size/src.stat().st_size),2),d.execute('pragma quick_check').fetchone(),flush=True)
  d.execute('attach ? as orig',(str(src),))
  print('rowid drift',d.execute('select count(*) from main.nodes n join orig.nodes o on n.id=o.id where n.rowid!=o.rowid').fetchone())
  if variant=='balanced':
   for t in ['r','e','a','sets','names','paths','ids']:
    print(t,d.execute('select count(*) from '+t).fetchone()[0],end=' ')
   print()
  d.close()
