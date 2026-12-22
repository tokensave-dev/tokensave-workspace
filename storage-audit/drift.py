import sqlite3,sys
from pathlib import Path
p=Path(sys.argv[1])
d=sqlite3.connect('file:'+str(p/'benchmarks.db')+'?mode=ro',uri=True)
d.execute('attach ? as post',('file:'+str(p/'benchmarks/.tokensave/beta/tokensave.db')+'?mode=ro',))
for x,y in [('main','post'),('post','main')]:
 for row in d.execute(f'''with diff as (
 select source,target,kind,line,resolved_by from {x}.edges except
 select source,target,kind,line,resolved_by from {y}.edges)
 select a.file_path,a.name,diff.line,b.file_path,b.name,b.start_line,b.id,diff.resolved_by
 from diff join {x}.nodes a on a.id=source join {x}.nodes b on b.id=target'''):
  print(x,row)
