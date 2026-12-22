set -euo pipefail
base=$(mktemp -d "${AUDIT_TMP:-/tmp}"/audit-run.XXXXXX)
echo "$base"
for i in plugins benchmarks core; do
 mkdir "$base/$i"
 git -C "$i" archive "$(git rev-parse 05b3d9bcb3ce496497185b84a96816bd97e984fb:$i)" | tar -x -C "$base/$i"
done
