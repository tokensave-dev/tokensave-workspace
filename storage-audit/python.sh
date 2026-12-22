set -eu
A=$PWD/storage-audit
cd "$1"
mkdir stdlib
dpkg-query -W libpython3.14-stdlib libpython3.14-minimal
(cd /usr/lib/python3.14 && find . -type f -name '*.py' -print0 | sort -z |tar -cf - --null -T -) |tar -xf - -C stdlib
(cd stdlib && find . -type f -print0 |sort -z|xargs -0 sha256sum|sha256sum)
python3 "$A/run.py" "$PWD" stdlib
sed "s/%.rs/%.py/g;s/pub fn storage_probe_marker() {}/def storage_probe_marker(): pass/g" "$A/cycles.py" > pycycles.py
python3 pycycles.py "$PWD" stdlib
python3 "$A/query.py" "$PWD" stdlib
