set -eu
A=$PWD/storage-audit
for i in 1 2; do
 base=$(bash "$A/setup.sh")
 echo "Repeat fixtures in $base" >&2
 python3 "$A/run.py" "$base" plugins benchmarks core
 python3 - "$base" <<'PY'
import sqlite3,sys
d=sqlite3.connect('file:'+sys.argv[1]+'/benchmarks/.tokensave/beta/tokensave.db?mode=ro',uri=True)
print(d.execute("select target from edges where source like 'function:28f3fb%' and line=721").fetchall())
PY
done
